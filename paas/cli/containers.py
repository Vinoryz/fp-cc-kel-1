import time

from .api import addon, wait_job, APIError


def is_not_found(error):
    return "HTTP 404" in str(error)


def get_container(name, token):
    return addon("GET", name, token)


def container_exists(name, token):
    try:
        return get_container(name, token)
    except APIError as exc:
        if is_not_found(exc):
            return None
        raise


def wait_container(name, token, timeout=1200):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        try:
            container = get_container(name, token)
            status = container.get("status")

            if status == "running":
                return container

            if status == "error":
                raise RuntimeError(
                    f"Container {name} berstatus error: {container}"
                )

        except APIError as exc:
            if not is_not_found(exc):
                raise

        time.sleep(3)

    raise RuntimeError(
        f"Timeout menunggu container {name} menjadi running."
    )


def create_container(spec, token):
    name = spec["name"]
    print(f"Membuat container {name}...")

    result = addon("POST", "", token, spec) or {}

    if result.get("job"):
        wait_job(result["job"], token)

    return wait_container(name, token)


def delete_container(name, token):
    if container_exists(name, token) is None:
        return

    print(f"Menghapus container {name}...")

    result = addon("DELETE", name, token) or {}

    if result.get("job"):
        wait_job(result["job"], token)

    deadline = time.monotonic() + 1200

    while time.monotonic() < deadline:
        if container_exists(name, token) is None:
            return

        time.sleep(2)

    raise RuntimeError(
        f"Container {name} belum berhasil dihapus."
    )


def get_logs(name, token, tail=100):
    return addon(
        "GET",
        f"{name}/logs?tail={int(tail)}",
        token
    )
