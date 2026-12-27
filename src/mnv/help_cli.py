"""Top-level command help."""

import argparse

EVERYDAY = ("demo", "doctor", "ingest", "find", "ask", "show", "mcp", "serve")
# These commands ship in separate phases.
PREVIEWS = {"demo": "try a sample meeting", "doctor": "check your setup"}


class ShortHelp(argparse.RawDescriptionHelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        # Keep diagnostic options in the options list and out of short usage.
        everyday = [action for action in actions if "--debug" not in action.option_strings]
        super().add_usage(usage, everyday, groups, prefix)

    def add_argument(self, action):
        if not isinstance(action, argparse._SubParsersAction):
            super().add_argument(action)
            return

        self.add_text(command_list(action, EVERYDAY))


def command_list(commands, names):
    descriptions = {item.dest: item.help for item in commands._get_subactions()}
    return "\n".join(
        f"  {name:<10} {descriptions.get(name, PREVIEWS.get(name, ''))}" for name in names
    )


def add_commands(parser):
    parser.formatter_class = ShortHelp
    parser.epilog = "Run mnv help --all to list the remaining commands."
    return parser.add_subparsers(dest="command", required=True, metavar="COMMAND", title="commands")


def register_help(commands):
    parser = commands.add_parser("help", help="list all commands", allow_abbrev=False)
    parser.set_defaults(help_commands=commands)
    parser.add_argument("--all", action="store_true", required=True, help="list all commands")
    return parser


def show_all(commands):
    print("commands:")
    print(command_list(commands, commands.choices))
    return 0
