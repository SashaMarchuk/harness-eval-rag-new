"""Host-local catalog administration."""

import json
from datetime import date

from mnv.audit import audit_change
from mnv.catalog import CatalogError, change_user, open_catalog
from mnv.catalog_keys import create_key, revoke_key
from mnv.diagnostics import Diagnostic


def register_admin_commands(subparsers):
    users = subparsers.add_parser("users", help="manage catalog users")
    commands = users.add_subparsers(dest="operation", required=True)
    add = commands.add_parser("add")
    add.add_argument("name")
    add.add_argument("--admin", action="store_true")
    commands.add_parser("list")
    commands.add_parser("remove").add_argument("name")
    update = commands.add_parser("set")
    update.add_argument("name")
    flags = update.add_mutually_exclusive_group(required=True)
    for choice in ("admin", "no-admin", "disable", "enable"):
        flags.add_argument(f"--{choice}", dest="change", action="store_const", const=choice)
    users.set_defaults(admin_handler=_users)

    teams = subparsers.add_parser("teams", help="manage teams and their members")
    teams.set_defaults(admin_handler=_teams)
    team_commands = teams.add_subparsers(dest="operation", required=True)
    team_commands.add_parser("list")
    for operation in ("add", "remove"):
        action = team_commands.add_parser(operation)
        action.add_argument("name", metavar="TEAM")
        action.add_argument("--user", metavar="USER")

    grants = subparsers.add_parser("grants", help="manage collection read grants")
    grants.set_defaults(admin_handler=_grants)
    grant_commands = grants.add_subparsers(dest="operation", required=True)
    grant_commands.add_parser("list")
    for operation in ("add", "remove"):
        action = grant_commands.add_parser(operation)
        action.add_argument("--collection", required=True)
        target = action.add_mutually_exclusive_group(required=True)
        target.add_argument("--user")
        target.add_argument("--team")
        target.add_argument("--anyone", action="store_true")

    keys = subparsers.add_parser("keys", help="manage user API keys")
    keys.set_defaults(admin_handler=_keys)
    key_commands = keys.add_subparsers(dest="operation", required=True)
    create = key_commands.add_parser("create")
    create.add_argument("--user", required=True)
    create.add_argument("--expires", type=date.fromisoformat, metavar="DATE")
    key_commands.add_parser("list")
    key_commands.add_parser("revoke").add_argument("id", metavar="ID")


def _keys(db, args):
    if args.operation == "list":
        rows = db.execute("SELECT id, hint FROM api_keys ORDER BY id")
        return json.dumps([dict(row) for row in rows], ensure_ascii=False), None
    if args.operation == "create":
        return create_key(db, args.user, args.expires.isoformat() if args.expires else None)
    revoke_key(db, args.id)
    return None, args.id


def _users(db, args):
    if args.operation == "list":
        rows = db.execute("SELECT name, is_admin, disabled FROM users ORDER BY name")
        return json.dumps([dict(row) for row in rows]), None
    if args.operation == "add":
        db.execute("INSERT INTO users(name, is_admin) VALUES (?, ?)", (args.name, args.admin))
    else:
        change_user(db, args.name, args.change if args.operation == "set" else "remove")
    return None, args.name


def _teams(db, args):
    if args.operation == "list":
        rows = db.execute(
            "SELECT teams.name, memberships.user FROM teams "
            "LEFT JOIN memberships ON teams.name=memberships.team ORDER BY teams.name, user"
        )
        members = {}
        for name, user in rows:
            team = members.setdefault(name, [])
            if user is not None:
                team.append(user)
        return json.dumps(members), None

    if args.user is None:
        if args.operation == "add":
            db.execute("INSERT INTO teams(name) VALUES (?)", (args.name,))
        elif not db.execute("DELETE FROM teams WHERE name=?", (args.name,)).rowcount:
            raise CatalogError(Diagnostic("team does not exist"))
    elif args.operation == "add":
        db.execute("INSERT INTO memberships(team,user) VALUES (?,?)", (args.name, args.user))
    elif not db.execute(
        "DELETE FROM memberships WHERE team=? AND user=?", (args.name, args.user)
    ).rowcount:
        raise CatalogError(Diagnostic("membership does not exist"))
    return None, args.name


def _grants(db, args):
    if args.operation == "list":
        rows = db.execute("SELECT collection, user, team FROM grants ORDER BY collection, user, team")
        grants = []
        for collection, user, team in rows:
            if user is not None:
                principal = {"user": user}
            elif team is not None:
                principal = {"team": team}
            else:
                principal = {"anyone": True}
            grants.append({"collection": collection, **principal})
        return json.dumps(grants), None

    values = (args.collection, args.user, args.team)
    if args.operation == "add":
        db.execute("INSERT INTO grants(collection,user,team) VALUES (?,?,?)", values)
    elif not db.execute(
        "DELETE FROM grants WHERE collection=? AND user IS ? AND team IS ?", values
    ).rowcount:
        raise CatalogError(Diagnostic("grant does not exist"))
    return None, args.collection


def run_admin(args, config):
    with open_catalog(config.data_dir) as db, db:
        db.execute("BEGIN" if args.operation == "list" else "BEGIN IMMEDIATE")
        output, target = args.admin_handler(db, args)
        if target is not None:
            audit_change(config.data_dir, f"{args.command} {args.operation}", target)
    if output is not None:
        print(output)
    return 0
