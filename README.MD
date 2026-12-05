# homelab

Ansible prepares the existing `michae` host and deploys the Docker Compose services defined in `homelab/`.

The separate Pi and PC setup is documented in [homelab/README.md](homelab/README.md). Do not run its Pi stack alongside the Ansible deployment on the same host: both publish DNS ports, and the Ansible deployment can remove an existing `pihole` container.

> This project is heavily inspired and fork from [ritsu-pi](https://github.com/fahminlb33/ritsu-pi) by [@fahminlb33
](https://github.com/fahminlb33) for his awesome project!
