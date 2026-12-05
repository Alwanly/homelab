# Michae homelab

The always-on Raspberry Pi (`michae`) runs Pi-hole and Portainer. The Windows PC (`QWER-PC`) has a separate Portainer dashboard and can be woken by the Pi. The work laptop (`deval`) and Android phone (`Neverland`) are clients.

The files in this directory are the new setup. The root `start.sh` and `stop.sh`, and the existing Nginx, DNSCrypt, Pi-hole, Nextcloud, and Shinobi files, are **legacy** and are not part of this setup. Do not use the legacy scripts to operate the new stack. The root Ansible playbook is a separate deployment; do not run it alongside this Pi stack on the same host. Both publish DNS ports, and the playbook can remove an existing `pihole` container.

## Before starting

- On the Pi, use Raspberry Pi OS 64-bit, Python 3, and Docker Engine with the Compose v2 plugin (`docker compose version`). Install Docker using its [official instructions](https://docs.docker.com/engine/install/), and use a user authorized to run Docker. Docker access is effectively root access.
- Reserve the Pi's IPv4 address in your router. Find the current address with `hostname -I`; choose the LAN address, not a Docker address. Use a trusted home network.
- Check that TCP and UDP port 53 and TCP ports 8080 and 9443 are free on that address: `sudo ss -lntup`. Check for DNS listeners such as `systemd-resolved` and existing containers. Do not disable host DNS without understanding the impact.
- If the old Pi-hole is running, stop **only after checking its DNS users**: `docker compose -f pihole/docker-compose.yml down` from the repository root. This does not delete its bind-mounted data. Restore clients' previous DNS settings first if necessary. Do not use `down -v` or delete the old volume directories.
- This setup creates new Docker volumes and starts Pi-hole fresh; it does not migrate or erase the old installation. It is not a DHCP server. Pi-hole forwards DNS to Cloudflare's `1.1.1.1` and `1.0.0.1` without DNSCrypt; adjust `FTLCONF_dns_upstreams` in `pi/compose.yaml` if preferred.
- Do not forward these ports on your router or expose the Docker socket/API. Docker-published ports can bypass host firewall rules such as UFW; restrict access at the network/router level as well. Pi-hole's `ALL` DNS listening mode is required for Docker bridge networking and must not be exposed to the internet.

## Start the Pi

From the repository root on `michae`:

```sh
cp homelab/pi/.env.example homelab/pi/.env
nano homelab/pi/.env
```

Replace `PI_LAN_IP` with the Pi's actual reserved IPv4 address and set `TZ` if needed. The example address is not a default to use unchanged. The local `.env` is ignored by Git.

```sh
docker compose -f homelab/pi/compose.yaml config
docker compose -f homelab/pi/compose.yaml up -d
docker compose -f homelab/pi/compose.yaml ps
```

If a port is already in use, resolve the conflict before retrying. Immediately, from a trusted device on the home network:

1. Open `https://<PI_LAN_IP>:9443`, accept Portainer's initial self-signed certificate only after checking you are connecting to your Pi, create a strong unique admin account, and select the local Docker environment. If initial setup times out, restart the Portainer container and try again. Portainer controls the host via the Docker socket; protect this account like a root account.
2. Pi-hole is at `http://<PI_LAN_IP>:8080/admin/`. Its initial password is randomly generated, not committed to this repository. Find it with `docker compose -f homelab/pi/compose.yaml logs pihole` (do not share the logs), then change it with `docker compose -f homelab/pi/compose.yaml exec pihole pihole setpassword`. Choose a strong unique password. Pi-hole's local HTTP connection is not encrypted, so use only a trusted LAN.

Check DNS before changing any clients, replacing the example address with the Pi's actual LAN IP:

```sh
dig @192.168.1.10 example.com
```

Install `dnsutils` on the Pi if `dig` is unavailable. Test from another LAN device too. Only after it works, opt in by setting a client DNS server to the Pi's address, or change the router's DHCP DNS setting for the network. Record the original settings first. Some clients use encrypted/private DNS or a separately configured IPv6 DNS server and may bypass Pi-hole. Do not point the router or the Pi's own resolver at Pi-hole until you understand the consequences of outages and DNS loops.

To roll back, restore the previous client or router DNS settings and renew client leases before stopping Pi-hole. To stop the new stack without deleting data:

```sh
docker compose -f homelab/pi/compose.yaml down
```

`up -d` starts it again; data persists. The Pi's LAN IP must be present in `.env` for these Compose commands, including `down`. Check `docker compose ... logs` if a service fails. Never use `down -v` unless you deliberately intend to delete its data.

## On-demand Windows PC

On `QWER-PC`, enable hardware virtualization and WSL 2 as required by [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/). Install and start Docker Desktop in **Linux containers** mode. In PowerShell from a checkout of this repository:

```powershell
docker compose -f .\homelab\pc\compose.yaml config
docker compose -f .\homelab\pc\compose.yaml up -d
docker compose -f .\homelab\pc\compose.yaml ps
```

Open `https://localhost:9443` **on the PC**, create a separate strong Portainer admin account, and select its local Docker environment. The PC dashboard binds to loopback and is independent of the Pi. Docker Desktop must be running; waking Windows alone does not guarantee Docker Desktop or app containers have started. To stop without deleting data, run `docker compose -f .\homelab\pc\compose.yaml down`. PC apps are unavailable while the PC is off.

## Wake QWER-PC from the Pi

Connect the PC by Ethernet if possible. In Windows, run `ipconfig /all` and note the physical address of its wired adapter. Enable Wake-on-LAN in the PC's BIOS/UEFI and the Windows network adapter's power-management/advanced settings. Disable Windows Fast Startup if it prevents wake-up. Supported sleep or shutdown states depend on the PC, NIC and firmware; Wi-Fi wake-up may not work.

SSH into the Pi from `deval` or an SSH client on `Neverland`, then from the repository directory run:

```sh
python3 homelab/wake-pc.py AA:BB:CC:DD:EE:FF
```

Replace the example with the PC's actual wired MAC address. By default the script broadcasts to `255.255.255.255` on UDP port 9; if your LAN requires a subnet broadcast, supply e.g. `--broadcast 192.168.1.255` with the correct address for your subnet. The Pi and PC generally need to be on the same LAN/broadcast domain. Sending the packet does not confirm the PC started. Verify independently, and check firmware, Windows settings, link lights, power state, and network isolation if wake fails.

Use SSH key authentication and restrict who can log into the Pi. Local SSH and Wake-on-LAN do not require a public router port.

## Remote access with PiTunnel

The intended remote access is PiTunnel for the Pi-hole and Portainer interfaces, and SSH to run the wake command. **Remote setup is not enabled by these files.** PiTunnel's documentation and current authentication, encryption, and SSH capabilities could not be verified in this environment. Before creating any tunnel, consult [PiTunnel](https://www.pitunnel.com/) and verify its current pricing, tunnel support, access controls and encryption on the entire path, including protection against unauthenticated access. Initialize both admin accounts locally first. Enable remote access only if those requirements are met; otherwise leave the interface local. Do not tunnel the Docker socket or Docker API.

In particular, Portainer grants control over the Pi, and Pi-hole HTTP alone has no transport encryption. SSH must retain its own strong authentication and host-key verification even through a tunnel. If PiTunnel cannot provide a confirmed secure path to an interface, do not expose it; consult its current documentation or choose a verified private VPN. PiTunnel web access to Pi-hole does **not** make remote clients use Pi-hole DNS.

## Deploy future apps

In the appropriate Portainer dashboard, use **Stacks** to create a Compose stack. Check that the image supports the host architecture (ARM64 on the Pi), choose non-conflicting ports, and use named volumes for persistent data. For example, this local-only test app is reachable only from the host:

```yaml
services:
  web:
    image: nginx:stable-alpine
    restart: unless-stopped
    ports:
      - "127.0.0.1:8081:80"
```

Review app-specific authentication, backups, networking and image updates before publishing anything on the LAN. Do not publish a service to the internet by default. Existing Nextcloud and Shinobi definitions are unfinished legacy examples, not ready-to-deploy stacks.

## Backup, restore and updates

Back up before changes and store backups outside the Pi and PC. Pi-hole and Portainer use the named volumes `michae-homelab_pihole_data` and `michae-homelab_portainer_data`. Backups contain sensitive configuration and credentials: restrict access and protect the copies. On the Pi, from the repository root:

```sh
umask 077
docker compose -f homelab/pi/compose.yaml stop
docker volume inspect michae-homelab_pihole_data michae-homelab_portainer_data
mkdir -p backups
docker run --rm -v michae-homelab_pihole_data:/data:ro -v "$PWD/backups:/backup" alpine:3.21 tar czf /backup/pihole.tar.gz -C /data .
docker run --rm -v michae-homelab_portainer_data:/data:ro -v "$PWD/backups:/backup" alpine:3.21 tar czf /backup/portainer.tar.gz -C /data .
docker compose -f homelab/pi/compose.yaml start
```

For recovery, first stop the new stack, preserve the current volumes separately, then restore **trusted** archives into empty replacement volumes with the same names using a temporary container and `tar xzf`. Verify ownership and test the restored services before switching DNS back. Keep the `.env` and this repository backed up separately; they are not in the volumes. On the PC, back up and test recovery of `qwer-pc-homelab_portainer_data` using Portainer's backup/restore feature or an equivalent volume backup. Back up app volumes separately.

Pi-hole is pinned to a dated image tag; review its release notes and update the tag deliberately. Portainer uses the moving `lts` tag; review release notes before pulling it. After a backup, update the appropriate Compose stack with `docker compose -f <compose-file> pull` followed by `docker compose -f <compose-file> up -d`, then verify the web interfaces and DNS. Avoid automatic unattended upgrades without tested backups.
