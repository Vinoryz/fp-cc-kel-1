import os

bind = os.environ.get("BIND", "0.0.0.0:8000")
workers = 2
threads = 8
worker_class = "gthread"
worker_tmp_dir = "/dev/shm"
timeout = 30
graceful_timeout = 8  # container dihentikan paksa setelah 10 detik
keepalive = 5
control_socket_disable = True


def worker_exit(server, worker):
    # Simpan hitungan request terakhir sebelum replika berhenti.
    from app import close_pool, flush_usage

    flush_usage()
    close_pool()
