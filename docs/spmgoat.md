# spmgoat — Local Cluster Deployment & Feature Scenario

This document covers the custom build of pygoat used for security tooling validation, including the `yaml.load` detection scenario and how to update and redeploy.

---

## What Was Done

### 1. Dockerfile Fix

The upstream Dockerfile used `python:3.11.0b1-buster` (Debian Buster, EOL June 2024). The apt repositories no longer exist, so the image could not be built. Two minimal changes were made:

- Base image changed from `python:3.11.0b1-buster` to `python:3.11-bullseye`
- Pinned apt package versions removed (they were Buster-specific; the package names remain the same)

No other changes were made to the Dockerfile.

### 2. Kubernetes Manifests

Added `k8s/` directory with three manifests targeting the `spm-test` namespace:

| File | Purpose |
|---|---|
| `k8s/namespace.yaml` | Creates the `spm-test` namespace |
| `k8s/deployment.yaml` | Deploys the spmgoat container (1 replica, `imagePullPolicy: Never`) |
| `k8s/service.yaml` | ClusterIP service mapping port 80 → container port 8000 |

`imagePullPolicy: Never` is required because the image is imported directly into k3s containerd rather than pulled from a registry.

### 3. yaml.load Detection Scenario

Added a new endpoint to the pygoat application that calls `yaml.load()` from PyYAML (already a project dependency at version 5.1). This is the unsafe form of the call — no `Loader` argument — which is the target function for detection.

**Changes made:**

- `introduction/views.py` — added `yaml_load_lab` view at the bottom of the file
- `introduction/urls.py` — registered the endpoint at `POST /yaml-load/`

The endpoint accepts a `data` POST parameter containing a YAML string, calls `yaml.load(data)` on it, and returns the parsed result as JSON.

### 4. Drive Script

`scripts/invoke_yaml_load.py` — a dependency-free Python script that calls the endpoint repeatedly for 15 minutes.

---

## Initial Deployment

```bash
# 1. Build the image
docker build -t spmgoat:v1.2.3 .

# 2. Import into k3s (k3s uses containerd, not the Docker daemon)
docker save spmgoat:v1.2.3 | sudo k3s ctr images import -

# Verify the full image reference (k3s stores as docker.io/library/spmgoat:<version>)
sudo k3s ctr images list | grep spmgoat

# 3. Create namespace and deploy
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

# 4. Verify
kubectl get pods -n spm-test
```

---

## Running the Detection Scenario

The script requires no third-party libraries. Point it at the service using a port-forward or whatever ingress you have configured.

```bash
# Port-forward the service locally
kubectl port-forward svc/spmgoat 8000:80 -n spm-test &

# Run the script (15 minutes, one call every 5 seconds)
python scripts/invoke_yaml_load.py http://localhost:8000
```

The script prints a status line for each call showing elapsed time, call count, HTTP status, and the payload used.

---

## Updating and Redeploying

Follow this process each time you change the application code.

### 1. Bump the version

Choose the next semantic version. Patch (`v1.2.x`) for small changes, minor (`v1.x.0`) for new scenarios.

### 2. Build the new image

```bash
docker build -t spmgoat:<new-version> .
```

### 3. Import into k3s

```bash
docker save spmgoat:<new-version> | sudo k3s ctr images import -
```

### 4. Update the deployment

```bash
kubectl set image deployment/spmgoat spmgoat=docker.io/library/spmgoat:<new-version> -n spm-test
kubectl rollout status deployment/spmgoat -n spm-test
```

This performs a rolling update with zero downtime. The `deployment.yaml` manifest does not need to be edited for image tag changes — `kubectl set image` updates the running deployment directly.

### 5. Update deployment.yaml (optional but recommended)

If you want the manifest to reflect the current version, edit the `image:` line in `k8s/deployment.yaml`:

```yaml
image: spmgoat:<new-version>
```

Then commit the change alongside your code changes so the branch stays in sync.

---

## Cluster Context

| Setting | Value |
|---|---|
| kubectl context | `xyz` |
| Namespace | `spm-test` |
| Service | `spmgoat` (ClusterIP, port 80) |
| k3s node | `server1` |
