"""Small elevated helper for creating requested Windows skill symlinks."""

import base64
import json
import sys
from pathlib import Path

import anyio

from specle.change_record import is_change_name
from specle.file_writing import replace_text


async def _run(payload: str, result: Path) -> int:
    try:
        request = json.loads(base64.b64decode(payload, validate=True))
        if (
            not isinstance(request, dict)
            or not isinstance(request.get("links"), str)
            or not isinstance(request.get("targets"), str)
            or not isinstance(request.get("names"), list)
            or not all(
                isinstance(name, str) and is_change_name(name)
                for name in request["names"]
            )
        ):
            raise TypeError("invalid link request")
        links = anyio.Path(request["links"])
        targets = anyio.Path(request["targets"])
        if not links.is_absolute() or not targets.is_absolute():
            raise ValueError("skill link roots must be absolute")
    except (ValueError, TypeError) as error:
        await replace_text(
            anyio.Path(result), json.dumps({"created": [], "errors": [str(error)]})
        )
        return 1
    created = []
    errors = []
    for name in request["names"]:
        try:
            link = links / name
            target = targets / name
            if (
                not link.is_absolute()
                or not target.is_absolute()
                or not await target.is_dir()
            ):
                raise ValueError(f"invalid skill link paths: {link}")
            await link.symlink_to(target, target_is_directory=True)
            created.append(link.name)
        except (OSError, ValueError, TypeError) as error:
            errors.append(str(error))
        await replace_text(
            anyio.Path(result),
            json.dumps({"created": created, "errors": errors}) + "\n",
        )
    return 1 if errors else 0


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("expected link payload and result path")
    raise SystemExit(anyio.run(_run, sys.argv[1], Path(sys.argv[2])))


if __name__ == "__main__":
    main()
