# homelab

This repository is the IaaS setup for one Raspberry Pi and one Windows PC.

## Setup

Follow [the homelab setup guide](homelab/README.md) from start to finish:

1. Prepare the Raspberry Pi.
2. Deploy Pi-hole and Portainer on the Pi.
3. Deploy the local Portainer dashboard on the Windows PC.
4. Configure and test Wake-on-LAN.
5. Decide whether to enable remote access.
6. Create backups and apply updates.

The setup guide is the source of truth for `homelab/pi/compose.yaml`, `homelab/pc/compose.yaml`, and `homelab/wake-pc.py`.

> This project is heavily inspired and fork from [ritsu-pi](https://github.com/fahminlb33/ritsu-pi) by [@fahminlb33
](https://github.com/fahminlb33) for his awesome project!
