"""Host-local catalog administration."""

import json

from mnv.audit import audit_change
from mnv.catalog import change_user, open_catalog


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


def _users(db, args):
    if args.operation == "list":
        rows = db.execute("SELECT name, is_admin, disabled FROM users ORDER BY name")
        return json.dumps([dict(row) for row in rows]), None
    if args.operation == "add":
        db.execute("INSERT INTO users(name, is_admin) VALUES (?, ?)", (args.name, args.admin))
    else:
        change_user(db, args.name, args.change if args.operation == "set" else "remove")
    return None, args.name


def run_admin(args, config):
    with open_catalog(config.data_dir) as db, db:
        db.execute("BEGIN" if args.operation == "list" else "BEGIN IMMEDIATE")
        output, target = args.admin_handler(db, args)
        if target is not None:
            audit_change(config.data_dir, f"{args.command} {args.operation}", target)
    if output is not None:
        print(output)
    return 0
