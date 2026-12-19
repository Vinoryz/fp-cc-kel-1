
from .api import vdc, VDC_ADDON, VDC_API
from .containers import container_exists, create_container


ROUTER_MEMORY_MB = 64
ROUTER_PORT = 80
FIRST_CAMPUS_PORT = 47100
LAST_CAMPUS_PORT = 47999


def get_port_reservations(token):
    result = vdc("GET", "tenant/ports", token)

    if isinstance(result, dict):
        ports = result.get("ports", result.get("items", []))
    else:
        ports = result

    if not isinstance(ports, list):
        raise RuntimeError("Format respons reservasi port tidak valid.")

    return ports


def choose_campus_port(token):
    reservations = get_port_reservations(token)
    used_ports = set()

    for item in reservations:
        if not isinstance(item, dict):
            continue

        port = item.get("campus_port")
        if port is not None:
            used_ports.add(int(port))

    for port in range(FIRST_CAMPUS_PORT, LAST_CAMPUS_PORT + 1):
        if port not in used_ports:
            return port

    raise RuntimeError(
        f"Rentang campus port {FIRST_CAMPUS_PORT}-"
        f"{LAST_CAMPUS_PORT} penuh."
    )


def reserve_campus_port(app_state, router, token):
    host = router.get("host")
    ports = router.get("ports") or []

    if not host or not ports:
        raise RuntimeError("Informasi host/port router tidak lengkap.")

    host_port = ports[0].get("host_port")

    if host_port is None:
        raise RuntimeError("host_port router tidak ditemukan.")

    host_port = int(host_port)
    reservations = get_port_reservations(token)

    campus_port = app_state.get("campus_port")

    if campus_port is None:
        campus_port = choose_campus_port(token)
        app_state["campus_port"] = campus_port

    campus_port = int(campus_port)

    current = next(
        (
            item for item in reservations
            if int(item.get("campus_port", -1)) == campus_port
        ),
        None,
    )

    if current:
        same_target = current.get("target") == host
        same_port = int(current.get("port", -1)) == host_port

        if same_target and same_port:
            app_state["router_host"] = host
            app_state["router_host_port"] = host_port
            return campus_port

        previous_host = app_state.get("router_host")

        # Jangan mengambil alih port yang dimiliki target lain.
        if not previous_host or current.get("target") != previous_host:
            raise RuntimeError(
                f"Campus port {campus_port} sudah digunakan "
                "oleh target lain."
            )

        vdc("DELETE", f"tenant/ports/{campus_port}", token)

    vdc(
        "POST",
        "tenant/ports",
        token,
        {
            "target": host,
            "port": host_port,
            "campus_port": campus_port,
            "protocol": "tcp",
        },
    )

    app_state["router_host"] = host
    app_state["router_host_port"] = host_port

    return campus_port


def release_campus_port(app_state, token):
    campus_port = app_state.get("campus_port")

    if campus_port is None:
        return

    reservations = get_port_reservations(token)

    current = next(
        (
            item for item in reservations
            if int(item.get("campus_port", -1)) == int(campus_port)
        ),
        None,
    )

    if current is None:
        return

    expected_host = app_state.get("router_host")

    if expected_host and current.get("target") != expected_host:
        raise RuntimeError(
            f"Campus port {campus_port} sekarang dimiliki target lain. "
            "Tidak akan menghapus reservasi tersebut."
        )

    vdc("DELETE", f"tenant/ports/{campus_port}", token)


def _get_r5_router_module():
    try:
        from ..router import router as r5_router
    except ImportError as exc:
        raise RuntimeError(
            "Modul router R5 belum tersedia. "
            "Pastikan paas/router/router.py sudah diintegrasikan."
        ) from exc

    # Samakan endpoint R5 dengan endpoint yang digunakan CLI.
    r5_router.ADDON = VDC_ADDON
    r5_router.API = VDC_API

    return r5_router


def ensure_router(app, app_state, token):
    r5_router = _get_r5_router_module()
    name = f"{app}-rt"

    # Ambil replica running melalui helper resmi R5.
    replicas = r5_router.replicas_of(app, token)

    if not replicas:
        raise RuntimeError(
            f"Tidak ditemukan replica running untuk aplikasi '{app}'."
        )

    router = container_exists(name, token)

    if router is None:
        spec = {
            "name": name,
            "image": "nginx:alpine",
            "ports": [ROUTER_PORT],
            "expose": "internal",
            "mem_mb": ROUTER_MEMORY_MB,
            "command": [
                "sh",
                "-c",
                "rm -f /etc/nginx/conf.d/default.conf && "
                "exec nginx -g 'daemon off;'",
            ],
        }

        router = create_container(spec, token)

    elif router.get("status") != "running":
        raise RuntimeError(
            f"Router {name} tidak running. Jalankan heal {app}."
        )

    try:
        config = r5_router.nginx_config(replicas)
        r5_router.apply(app, config, token)

    except r5_router.RouterError as exc:
        raise RuntimeError(
            f"Gagal memperbarui konfigurasi router {name}: {exc}"
        ) from exc

    # Ambil informasi terbaru setelah konfigurasi diterapkan.
    router = container_exists(name, token)

    if router is None or router.get("status") != "running":
        raise RuntimeError(
            f"Router {name} tidak running setelah konfigurasi."
        )

    reserve_campus_port(app_state, router, token)

    return router
