# Michae homelab

The always-on Raspberry Pi (`michae`) runs Pi-hole and Portainer. The Windows PC (`QWER-PC`) has a separate Portainer dashboard and can be woken by the Pi. The work laptop (`deval`) and Android phone (`Neverland`) are clients.

## 1. Prepare the Raspberry Pi

1. Install Raspberry Pi OS 64-bit and Python 3.
2. Clone this repository on the Pi and enter the repository root:

```sh
git clone https://github.com/Alwanly/homelab.git
cd homelab
```

3. Install Docker Engine using its [official instructions](https://docs.docker.com/engine/install/).
4. Install the Docker Compose v2 plugin and verify it:

```sh
docker compose version
```

5. Configure the account that will run Docker. Docker access is effectively root access.
6. Reserve the Pi's IPv4 address in the router:

```sh
hostname -I
```

Choose the LAN address, not a Docker address.

7. Check the Pi's DNS and web ports:

```sh
sudo ss -lntup
```

TCP and UDP port 53 and TCP ports 8080 and 9443 must be free on the reserved address. Check for `systemd-resolved` and existing containers.

This setup creates new Docker volumes and starts Pi-hole fresh. It is not a DHCP server. By default, Pi-hole forwards DNS to Cloudflare's `1.1.1.1` and `1.0.0.1`. Adjust `FTLCONF_dns_upstreams` in `pi/compose.yaml` if needed.

Do not forward the DNS, Portainer, or Pi-hole ports on the router and do not expose the Docker socket or API. Pi-hole's `ALL` DNS listening mode is required for Docker bridge networking and must not be reachable from the internet.

## 2. Deploy Pi-hole and Portainer

1. From the repository root on `michae`, create the local environment file:

```sh
cp homelab/pi/.env.example homelab/pi/.env
nano homelab/pi/.env
```

2. Replace `PI_LAN_IP` with the Pi's actual reserved IPv4 address and set `TZ` if needed. The example address is not a default to use unchanged. The local `.env` is ignored by Git.

3. Validate and start the stack:

```sh
docker compose -f homelab/pi/compose.yaml config
docker compose -f homelab/pi/compose.yaml up -d
docker compose -f homelab/pi/compose.yaml ps
```

If a port is already in use, resolve the conflict before retrying.

4. From a trusted device on the home network, open `https://<PI_LAN_IP>:9443`.
5. Accept the self-signed certificate only after verifying the address belongs to the Pi.
6. Create a strong unique Portainer admin account and select the local Docker environment.
7. If initial setup times out, restart Portainer:

```sh
docker compose -f homelab/pi/compose.yaml restart portainer
```

Portainer controls the host through the Docker socket and must be protected like a root account.

8. Open `http://<PI_LAN_IP>:8080/admin/`.
9. Find the randomly generated Pi-hole password:

```sh
docker compose -f homelab/pi/compose.yaml logs pihole
```

Do not share the log output.

10. Change the password:

```sh
docker compose -f homelab/pi/compose.yaml exec pihole pihole setpassword
```

Pi-hole's local HTTP connection is not encrypted, so use it only on the trusted LAN.

## 3. Verify DNS before changing clients

1. Replace the example address below with the Pi's actual LAN IP:

```sh
dig @192.168.1.10 example.com
```

2. Install `dnsutils` on the Pi if `dig` is unavailable.
3. Test from another LAN device.
4. Record the existing client and router DNS settings.
5. Only after DNS works, opt in by setting one client at a time or changing the router's DHCP DNS setting.

Some clients use encrypted/private DNS or a separately configured IPv6 DNS server and may bypass Pi-hole. Do not point the router or the Pi's own resolver at Pi-hole until you understand the consequences of outages and DNS loops.

To roll back, restore the previous settings and renew client leases before stopping Pi-hole.

To stop the new stack without deleting data:

```sh
docker compose -f homelab/pi/compose.yaml down
```

`docker compose ... up -d` starts it again with existing data. The Pi's LAN IP must remain in `.env`. Check `docker compose ... logs` if a service fails. Never use `down -v` unless you deliberately intend to delete the data.

## 4. Deploy Portainer on the Windows PC

1. On `QWER-PC`, enable hardware virtualization and WSL 2 as required by [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/).
2. Install Docker Desktop.
3. Start Docker Desktop in **Linux containers** mode.
4. In PowerShell, from a checkout of this repository, validate and start the stack:

```powershell
docker compose -f .\homelab\pc\compose.yaml config
docker compose -f .\homelab\pc\compose.yaml up -d
docker compose -f .\homelab\pc\compose.yaml ps
```

5. Open `https://localhost:9443` on the PC.
6. Create a separate strong Portainer admin account and select the local Docker environment.

The PC dashboard binds to loopback and is independent of the Pi. Docker Desktop must be running; waking Windows alone does not guarantee Docker Desktop or app containers have started.

To stop without deleting data:

```powershell
docker compose -f .\homelab\pc\compose.yaml down
```

PC apps are unavailable while the PC is off.

## 5. Configure Wake-on-LAN

1. Connect the PC by Ethernet.
2. In Windows, run `ipconfig /all` and record the physical address of the wired adapter.
3. Enable Wake-on-LAN in the PC's BIOS/UEFI.
4. Enable Wake-on-LAN in the Windows network adapter's power-management and advanced settings.
5. Disable Windows Fast Startup if it prevents wake-up.

Supported sleep or shutdown states depend on the PC, NIC, and firmware. Wi-Fi wake-up may not work.

6. From `deval` or `Neverland`, SSH into the Pi.
7. From the repository directory on the Pi, run:

```sh
python3 homelab/wake-pc.py AA:BB:CC:DD:EE:FF
```

Replace the example with the PC's actual wired MAC address.

By default, the script broadcasts to `255.255.255.255` on UDP port 9. If the LAN requires a subnet broadcast, supply the correct address for the subnet:

```sh
python3 homelab/wake-pc.py AA:BB:CC:DD:EE:FF --broadcast 192.168.1.255
```

The Pi and PC generally need to be on the same LAN/broadcast domain. Sending the packet does not confirm that the PC started. Verify independently and check firmware, Windows settings, link lights, power state, and network isolation if wake fails.

Use SSH key authentication and restrict who can log into the Pi. Local SSH and Wake-on-LAN do not require a public router port.

## 6. Decide whether to enable remote access

The intended remote access is PiTunnel for the Pi-hole and Portainer interfaces, and SSH to run the wake command. **Remote setup is not enabled by these files.** PiTunnel's documentation and current authentication, encryption, and SSH capabilities could not be verified in this environment. Before creating any tunnel, consult [PiTunnel](https://www.pitunnel.com/) and verify its current pricing, tunnel support, access controls and encryption on the entire path, including protection against unauthenticated access. Initialize both admin accounts locally first. Enable remote access only if those requirements are met; otherwise leave the interface local. Do not tunnel the Docker socket or Docker API.

In particular, Portainer grants control over the Pi, and Pi-hole HTTP alone has no transport encryption. SSH must retain its own strong authentication and host-key verification even through a tunnel. If PiTunnel cannot provide a confirmed secure path to an interface, do not expose it; consult its current documentation or choose a verified private VPN. PiTunnel web access to Pi-hole does **not** make remote clients use Pi-hole DNS.

## 7. Deploy future apps

In the appropriate Portainer dashboard, use **Stacks** to create a Compose stack. Check that the image supports the host architecture (ARM64 on the Pi), choose non-conflicting ports, and use named volumes for persistent data. For example, this local-only test app is reachable only from the host:

```yaml
services:
  web:
    image: nginx:stable-alpine
    restart: unless-stopped
    ports:
      - "127.0.0.1:8081:80"
```

Review app-specific authentication, backups, networking and image updates before publishing anything on the LAN. Do not publish a service to the internet by default.

## 8. Back up the Pi

1. Store backups outside the Pi and PC.
2. Use `umask 077` and stop the stack:

```sh
umask 077
docker compose -f homelab/pi/compose.yaml stop
```

Pi-hole and Portainer use `michae-homelab_pihole_data` and `michae-homelab_portainer_data`. Backups contain sensitive configuration and credentials. Restrict access and protect the copies.

3. From the repository root on the Pi, inspect the volumes and create backup archives:

```sh
docker volume inspect michae-homelab_pihole_data michae-homelab_portainer_data
mkdir -p backups
docker run --rm -v michae-homelab_pihole_data:/data:ro -v "$PWD/backups:/backup" alpine:3.21 tar czf /backup/pihole.tar.gz -C /data .
docker run --rm -v michae-homelab_portainer_data:/data:ro -v "$PWD/backups:/backup" alpine:3.21 tar czf /backup/portainer.tar.gz -C /data .
docker compose -f homelab/pi/compose.yaml start
```

4. Copy the archives and `.env` file outside the Pi.

For recovery:

1. Stop the stack.
2. Preserve the current volumes separately.
3. Restore only trusted archives into empty replacement volumes with the same names.
4. Verify ownership and test the restored services before switching DNS back.
5. Keep `.env` and the repository backed up separately because they are not in the Docker volumes.

On the PC, back up and test recovery of `qwer-pc-homelab_portainer_data` using Portainer's backup/restore feature or an equivalent volume backup. Back up app volumes separately.

## 9. Apply updates

Pi-hole is pinned to a dated image tag; review its release notes and update the tag deliberately. Portainer uses the moving `lts` tag; review release notes before pulling it. After a backup, update the appropriate Compose stack with `docker compose -f <compose-file> pull` followed by `docker compose -f <compose-file> up -d`, then verify the web interfaces and DNS. Avoid automatic unattended upgrades without tested backups.
