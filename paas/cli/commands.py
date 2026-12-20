import json
import re

from .api import addon, get_token, APIError
from .state import load_state, save_state, new_app_state
from .containers import (
    container_exists,
    get_container,
    get_logs,
    create_container,
)
from .replicas import (
    create_replica,
    delete_replica,
    get_replicas,
)
from .router import (
    ensure_router,
    release_campus_port,
)


APP_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9-]{0,39}$")


def validate_app_name(app):
    if not APP_NAME_PATTERN.fullmatch(app):
        raise RuntimeError(
            "Nama aplikasi hanya boleh berisi huruf, angka, "
            "dan tanda hubung; maksimal 40 karakter."
        )


def get_app_state(state, app):
    app_state = state["apps"].get(app)

    if app_state is None:
        raise RuntimeError(
            f"Aplikasi '{app}' tidak ditemukan. "
            "Jalankan deploy terlebih dahulu."
        )

    return app_state


def persist(state):
    save_state(state)


def get_actual_replicas(app_state, token):
    actual = []

    for name in app_state.get("replicas", []):
        container = container_exists(name, token)

        if container and container.get("status") == "running":
            actual.append(name)

    return actual


def get_router(app, token):
    return container_exists(f"{app}-rt", token)


def get_container_list(token):
    result = addon("GET", "", token)

    if isinstance(result, list):
        return result

    if isinstance(result, dict):
        for key in ("containers", "items", "data"):
            value = result.get(key)
            if isinstance(value, list):
                return value

    raise RuntimeError(
        "Format daftar container dari Addon API tidak dikenali."
    )


def reconstruct_state(state, token):
    """
    Merekonstruksi daftar aplikasi dari container yang ada.
    Informasi router dan campus port diperoleh melalui modul R5.
    """
    from .router import _get_r5_router_module

    r5 = _get_r5_router_module()
    containers = get_container_list(token)

    grouped = {}

    for container in containers:
        if not isinstance(container, dict):
            continue

        name = container.get("name", "")

        if name.endswith("-rt"):
            continue

        match = re.fullmatch(r"(.+)-(\d+)", name)

        if not match:
            continue

        app = match.group(1)
        number = int(match.group(2))

        grouped.setdefault(app, []).append((number, container))

    for app, entries in grouped.items():
        entries.sort(key=lambda item: item[0])

        replicas = [container["name"] for _, container in entries]
        latest = entries[-1][1]

        if app not in state["apps"]:
            app_state = new_app_state(latest.get("image", ""))
        else:
            app_state = state["apps"][app]

        app_state["replicas"] = replicas
        app_state["next_replica"] = max(
            app_state.get("next_replica", 1),
            max(number for number, _ in entries) + 1,
        )

        app_state["image"] = latest.get(
            "image",
            app_state.get("image", ""),
        )

        app_state["env"] = latest.get(
            "env",
            app_state.get("env", {}),
        )

        router, entry = r5.port_of_router(app, token)

        from .router import _sync_router_state
        _sync_router_state(app_state, router, entry)

        state["apps"][app] = app_state

    persist(state)
    return state


def load_or_reconstruct_state(token):
    state = load_state()
    return reconstruct_state(state, token)


def get_running_replica_containers(app_state, token):
    replicas = []

    for name in app_state.get("replicas", []):
        container = container_exists(name, token)

        if container and container.get("status") == "running":
            replicas.append(container)

    return replicas


def command_deploy(app, image):
    validate_app_name(app)

    token = get_token()
    state = load_or_reconstruct_state(token)

    # Deploy aplikasi baru.
    if app not in state["apps"]:
        app_state = new_app_state(image)
        state["apps"][app] = app_state
        persist(state)

        try:
            create_replica(
                app, app_state, token, lambda: persist(state)
            )

            replicas = get_running_replica_containers(app_state, token)
            if not replicas:
                raise RuntimeError("Tidak ada replica running setelah deploy.")

            ensure_router(app, app_state, token)
            persist(state)

            print(f"Aplikasi '{app}' berhasil di-deploy.")
            print(f"URL: http://<lab-pc>:{app_state['campus_port']}")
        except Exception:
            print("Deploy belum selesai. State dipertahankan untuk pemulihan.")
            raise
        return

    # Deploy ulang aplikasi yang sudah ada.
    app_state = state["apps"][app]
    old_replicas = get_running_replica_containers(app_state, token)

    if not old_replicas:
        raise RuntimeError(
            f"Aplikasi '{app}' tidak memiliki replica running."
        )

    old_image = app_state.get("image")

    # Image sama: tidak perlu melakukan deploy ulang.
    if old_image == image:
        print("unchanged")
        return

    old_names = [replica["name"] for replica in old_replicas]
    replica_count = len(old_replicas)

    new_names = []
    new_replicas = []
    router_switched = False

    app_state["image"] = image
    persist(state)

    try:
        # 1. Buat replica baru dan tunggu sampai running.
        for _ in range(replica_count):
            previous_count = len(app_state.get("replicas", []))

            container = create_replica(
                app, app_state, token, lambda: persist(state)
            )

            created_names = app_state.get("replicas", [])[previous_count:]

            new_names.extend(created_names)
            new_replicas.append(container)

        if len(new_replicas) != replica_count:
            raise RuntimeError(
                "Jumlah replica baru tidak sesuai dengan replica lama."
            )

        # 2. Alihkan router hanya ke replica baru.
        ensure_router(
            app,
            app_state,
            token,
            replicas=new_replicas,
        )
        router_switched = True

        # 3. Hapus replica lama setelah router berhasil dialihkan.
        for name in old_names:
            delete_replica(
                app_state,
                name,
                token,
                lambda: persist(state),
            )

        persist(state)

    except Exception:
        if not router_switched:
            # Router belum berhasil dialihkan.
            # Pertahankan replica lama dan bersihkan replica baru.
            for name in reversed(new_names):
                try:
                    delete_replica(
                        app_state,
                        name,
                        token,
                        lambda: persist(state),
                    )
                except Exception:
                    pass

            app_state["image"] = old_image
            persist(state)

            try:
                ensure_router(app, app_state, token)
            except Exception:
                print(
                    "Peringatan: Router perlu dipulihkan "
                    "dengan perintah heal."
                )
        else:
            # Router sudah menggunakan replica baru.
            # Jangan hapus replica baru jika penghapusan replica lama gagal.
            print(
                "Rolling update belum selesai. Router sudah menggunakan "
                "replica baru; state dipertahankan untuk pemulihan."
            )

        raise

    print(
        f"Rolling update '{app}' berhasil: "
        f"{old_image} -> {image} ({replica_count} replica)."
    )


def command_scale(app, count):
    validate_app_name(app)

    if count < 1 or count > 20:
        raise RuntimeError("Jumlah replica harus antara 1 dan 20.")

    token = get_token()
    state = load_or_reconstruct_state(token)
    app_state = get_app_state(state, app)

    actual = get_actual_replicas(app_state, token)
    desired = len(actual)

    if desired == count:
        print("unchanged")
        return

    if count > desired:
        for _ in range(count - desired):
            create_replica(
                app,
                app_state,
                token,
                lambda: persist(state),
            )

    else:
        to_remove = actual[count:]

        for name in reversed(to_remove):
            delete_replica(
                app_state,
                name,
                token,
                lambda: persist(state),
            )

    replicas = get_running_replica_containers(app_state, token)

    if not replicas:
        raise RuntimeError("Tidak ada replica running setelah scale.")

    ensure_router(app, app_state, token)
    persist(state)

    print(
        f"Scale '{app}' selesai: "
        f"{len(replicas)} replica running."
    )


def command_logs(app, tail=100):
    validate_app_name(app)

    token = get_token()
    state = load_or_reconstruct_state(token)
    app_state = get_app_state(state, app)

    replicas = app_state.get("replicas", [])

    if not replicas:
        raise RuntimeError("Aplikasi tidak memiliki replica.")

    for name in replicas:
        print(f"\n===== LOGS: {name} =====")
        result = get_logs(name, token, tail)

        if isinstance(result, dict):
            print(result.get("logs", result))
        else:
            print(result)


def command_env(app, assignments):
    validate_app_name(app)

    token = get_token()
    state = load_or_reconstruct_state(token)
    app_state = get_app_state(state, app)

    new_env = dict(app_state.get("env", {}))

    for assignment in assignments:
        if "=" not in assignment:
            raise RuntimeError(
                f"Format environment variable tidak valid: {assignment}"
            )

        key, value = assignment.split("=", 1)

        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise RuntimeError(f"Nama environment tidak valid: {key}")

        new_env[key] = value

    old_env = app_state.get("env", {})
    if new_env == old_env:
        print("unchanged")
        return

    old_replicas = get_actual_replicas(app_state, token)

    if not old_replicas:
        raise RuntimeError("Tidak ada replica running.")

    app_state["env"] = new_env
    persist(state)

    for name in old_replicas:
        delete_replica(
            app_state,
            name,
            token,
            lambda: persist(state),
        )

    for _ in range(len(old_replicas)):
        create_replica(
            app,
            app_state,
            token,
            lambda: persist(state),
        )

    replicas = get_running_replica_containers(app_state, token)

    if not replicas:
        raise RuntimeError(
            "Tidak ada replica running setelah pembaruan environment."
        )

    ensure_router(app, app_state, token)
    persist(state)

    print(f"Environment aplikasi '{app}' berhasil diperbarui.")


def command_list():
    token = get_token()
    state = load_or_reconstruct_state(token)

    if not state["apps"]:
        print("Belum ada aplikasi.")
        return

    print(
        f"{'APP':20} {'IMAGE':35} "
        f"{'REPLICAS':10} {'PORT':8} {'ROUTER':10}"
    )

    for app, app_state in sorted(state["apps"].items()):
        actual = get_running_replica_containers(app_state, token)
        router = get_router(app, token)

        router_status = (
            router.get("status", "unknown")
            if router else "missing"
        )

        print(
            f"{app:20} "
            f"{app_state.get('image', '')[:35]:35} "
            f"{len(actual):10} "
            f"{str(app_state.get('campus_port') or '-'):8} "
            f"{router_status:10}"
        )


def command_url(app):
    validate_app_name(app)

    token = get_token()
    state = load_or_reconstruct_state(token)
    app_state = get_app_state(state, app)

    port = app_state.get("campus_port")

    if port is None:
        raise RuntimeError("Campus port belum tersedia.")

    print(f"http://<lab-pc>:{port}")


def command_image(app):
    validate_app_name(app)

    token = get_token()
    state = load_or_reconstruct_state(token)
    app_state = get_app_state(state, app)

    print(app_state.get("image", "unknown"))


def command_heal(app):
    validate_app_name(app)

    token = get_token()
    state = load_or_reconstruct_state(token)
    app_state = get_app_state(state, app)

    replicas = get_running_replica_containers(app_state, token)

    if not replicas:
        raise RuntimeError(
            "Tidak ada replica running. "
            "Pulihkan replica terlebih dahulu."
        )

    ensure_router(app, app_state, token)
    persist(state)

    print(f"Router aplikasi '{app}' berhasil dipulihkan.")
    print(f"Campus port: {app_state.get('campus_port')}")


def command_delete(app):
    validate_app_name(app)

    token = get_token()
    state = load_or_reconstruct_state(token)

    if app not in state["apps"]:
        raise RuntimeError(f"Aplikasi '{app}' tidak ditemukan.")

    app_state = state["apps"][app]

    # Hapus seluruh replica aplikasi terlebih dahulu.
    for name in list(app_state.get("replicas", [])):
        delete_replica(
            app_state,
            name,
            token,
            lambda: persist(state),
        )

    # Setelah replica dihapus, hapus router dan reservasi campus port.
    release_campus_port(app_state, token, app)

    del state["apps"][app]
    persist(state)

    print(f"Aplikasi '{app}' berhasil dihapus.")
