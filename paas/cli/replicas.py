from .containers import (
    container_exists,
    create_container,
    delete_container,
)

REPLICA_MEMORY_MB = 400
APP_PORT = 8000


def next_replica_name(app, app_state):
    number = app_state.get("next_replica", 1)

    name = f"{app}-{number}"

    # Naikkan counter sebelum request API agar nama tidak digunakan ulang.
    app_state["next_replica"] = number + 1

    return name


def create_replica(app, app_state, token, save_state):
    name = next_replica_name(app, app_state)

    # Simpan counter sebelum membuat container.
    save_state()

    spec = {
        "name": name,
        "image": app_state["image"],
        "ports": [APP_PORT],
        "expose": "internal",
        "mem_mb": REPLICA_MEMORY_MB,
        "env": app_state.get("env", {}),
    }

    container = create_container(spec, token)

    app_state.setdefault("replicas", []).append(name)
    save_state()

    print(
        f"Replica {name} running "
        f"(host: {container.get('host', '-')})"
    )

    return container


def get_replicas(app_state, token):
    replicas = []

    for name in app_state.get("replicas", []):
        container = container_exists(name, token)

        if container is not None:
            replicas.append(container)

    return replicas


def remove_replica(app_state, name, save_state):
    app_state["replicas"] = [
        replica
        for replica in app_state.get("replicas", [])
        if replica != name
    ]

    save_state()


def delete_replica(app_state, name, token, save_state):
    delete_container(name, token)
    remove_replica(app_state, name, save_state)
