
import argparse
from pathlib import Path

from core import Service


def register_faces(args):
    tagger = Service(database_path=args.database)

    try:
        count = tagger.register_faces(
            name=args.name,
            paths=args.paths,
        )

        if count == 0:
            print("No faces detected. Nothing was registered.")
            return 1

        print(
            f"Registered {count} reference face(s) "
            f"for '{args.name}'."
        )

        return 0

    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}")
        return 1

    finally:
        tagger.close()


def build_parser():
    parser = argparse.ArgumentParser(
        prog="media-tagger",
        description="Media tagging and face recognition CLI",
    )

    parser.add_argument(
        "--database",
        type=Path,
        default=Path("./data/faces.db"),
        help="SQLite database location",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    register_parser = subparsers.add_parser(
        "register-faces",
        help="Register reference faces for a person",
    )

    register_parser.add_argument(
        "--name",
        required=True,
        help="Person's name",
    )

    register_parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="Image files or directories",
    )

    register_parser.set_defaults(func=register_faces)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    main()
