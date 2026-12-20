
# PaaS CLI

CLI untuk mengelola aplikasi pada tenant `paas` melalui VDC API dan
Addon Container API.

CLI tidak menggunakan Docker CLI maupun hubctl.

## Configuration

### Menjalankan dari PC lab

```bash
export VDC_API=http://127.0.0.1:36100
export VDC_ADDON=http://127.0.0.1:8091/addon/containers
export VDC_USER=paas-admin

read -rsp "Password paas-ci: " VDC_PASS
export VDC_PASS
echo
```

### Menjalankan dari laptop

Ganti `<lab-pc>` dengan alamat IP PC lab.

```bash
export VDC_API=http://<lab-pc>:36100
export VDC_ADDON=http://<lab-pc>:8080/addon/containers
export VDC_USER=paas-admin

read -rsp "Password paas-ci: " VDC_PASS
export VDC_PASS
echo
```

## Commands

Jalankan dari root repository:

```bash
python3 -m paas.cli.paas --help

python3 -m paas.cli.paas deploy notes crccheck/hello-world
python3 -m paas.cli.paas scale notes 2
python3 -m paas.cli.paas logs notes
python3 -m paas.cli.paas env notes DATABASE_URL=postgres://example
python3 -m paas.cli.paas list
python3 -m paas.cli.paas url notes
python3 -m paas.cli.paas image notes
python3 -m paas.cli.paas heal notes
python3 -m paas.cli.paas delete notes
```

## Runtime State

State aplikasi tersimpan pada:

```text
paas/.state/apps.json
```

Direktori tersebut tidak boleh dimasukkan ke Git.

Jika state lokal hilang, CLI harus dapat merekonstruksi informasi
aplikasi dari Addon API dan reservasi port tenant.

## Resource Conventions

| Resource | Konvensi |
|---|---|
| Replica | `<app>-<n>` |
| Router | `<app>-rt` |
| Replica memory | 400 MB |
| Router memory | 64 MB |
| Application port | 8000 |
| Router port | 80 |
| Router image | `nginx:alpine` |
| Router exposure | `internal` |

Campus port pertama dimulai dari `47100`.

Replica ID harus monotonically increasing dan tidak boleh digunakan
kembali setelah kegagalan maupun penghapusan.
