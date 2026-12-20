from .api import VDC_ADDON, VDC_API
from .containers import delete_container


def _get_r5_router_module():
    try:
        from ..router import router as r5_router
    except ImportError as exc:
        raise RuntimeError(
            f"Modul router R5 tidak dapat diimpor: {exc}"
        ) from exc

    r5_router.ADDON = VDC_ADDON
    r5_router.API = VDC_API

    return r5_router


def _sync_router_state(app_state, router, entry):
    app_state["campus_port"] = None
    app_state["router_host"] = None
    app_state["router_host_port"] = None

    if router:
        app_state["router_host"] = router.get("host")

        ports = router.get("ports") or []
        if ports:
            host_port = ports[0].get("host_port")
            if host_port is not None:
                app_state["router_host_port"] = int(host_port)

    if entry:
        campus_port = (
            entry.get("campus_port")
            or entry.get("public_port")
            or entry.get("external_port")
        )
        if campus_port is not None:
            app_state["campus_port"] = int(campus_port)


def ensure_router(app, app_state, token, replicas=None):
    """
    Memastikan router aplikasi tersedia dan konfigurasi upstream
    sesuai dengan replica yang ditentukan.

    Jika replicas tidak diberikan, gunakan seluruh replica running.
    """
    r5 = _get_r5_router_module()

    if replicas is None:
        replicas = r5.replicas_of(app, token)

    if not replicas:
        raise RuntimeError(
            f"Tidak ada replica untuk aplikasi '{app}'."
        )

    try:
        config = r5.nginx_config(replicas)
        router = r5.apply(app, config, token)
        router, entry = r5.port_of_router(app, token)

    except r5.RouterError as exc:
        raise RuntimeError(
            f"Gagal menyiapkan router '{app}': {exc}"
        ) from exc

    if not router or router.get("status") != "running":
        raise RuntimeError(
            f"Router '{app}-rt' tidak dalam kondisi running."
        )

    if not entry:
        raise RuntimeError(
            f"Campus port router '{app}-rt' tidak ditemukan."
        )

    _sync_router_state(app_state, router, entry)

    return router


def release_campus_port(app_state, token, app):
    """
    Menghapus router dan reservasi campus port miliknya.
    Operasi HTTP menggunakan helper milik modul R5.
    """
    r5 = _get_r5_router_module()

    router, entry = r5.port_of_router(app, token)

    if router:
        delete_container(f"{app}-rt", token)

    if entry:
        campus_port = r5._campus(entry)

        if campus_port is not None:
            try:
                r5.call(
                    "DELETE",
                    f"{r5.API}/tenant/ports/{campus_port}",
                    token,
                )
            except r5.RouterError as exc:
                raise RuntimeError(
                    f"Router dihapus, tetapi reservasi port "
                    f"{campus_port} gagal dilepas: {exc}"
                ) from exc

    _sync_router_state(app_state, None, None)
