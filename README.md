ModelRoute
An OpenChoreo engineering playground powered by synthetic inference workloads.

ModelRoute is a multi-component, Python-based application designed to explore OpenChoreo through practical platform engineering. It simulates inference workloads of varying computational intensity to demonstrate application delivery, service communication, autoscaling, observability and failure recovery without requiring real LLMs or GPUs.
Project status: In development. The architecture and capabilities below describe the intended implementation.

Objectives
The primary objective is to gain hands-on experience with OpenChoreo and its internal architecture. The application serves as a controlled environment for learning how distributed services are built, deployed, connected, scaled and monitored.
- Explore all five OpenChoreo planes through a single application.
- Understand source-to-deployment workflows, release management and component dependencies.
- Observe real Kubernetes autoscaling under synthetic CPU workloads.
- Investigate application failures using logs, metrics and resource status.
- Extend OpenChoreo through custom ComponentTypes and Traits, and explore its Go codebase.
Architecture
```mermaid
flowchart TD
    U[Browser] --> G[Data Plane Gateway]
    G --> F[Streamlit Dashboard]
    F <-->|REST API| R[FastAPI Inference Router]
    R --> A[Model Server A]
    R --> B[Model Server B]
    A --- HA[Horizontal Pod Autoscaler A]
    B --- HB[Horizontal Pod Autoscaler B]
    R -. Telemetry .-> O[Observability Plane]
    A -. Telemetry .-> O
    B -. Telemetry .-> O
```
The application is planned as four independently deployable OpenChoreo Components. Both model servers share the same implementation but use different environment configurations.
Component	Technology	Responsibility
Dashboard	Streamlit	Workload controls and application performance visualization
Inference Router	FastAPI	Traffic generation, request routing and performance tracking
Model Server A	FastAPI	Configurable synthetic inference processing
Model Server B	FastAPI	Configurable synthetic inference processing with a different performance profile


Synthetic inference workloads
The simulator uses repeated CPU-intensive calculations rather than real token generation. Token counts describe synthetic request profiles; they are not measurements of actual LLM inference.
Profile	Input tokens	Output tokens	Relative CPU work
Small	128	64	1x
Medium	1,024	256	4x
Large	4,096	1,024	16x


Computational intensity is configurable using environment variables and will be calibrated to the available cluster resources. Unlike sleep-based simulations, sustained CPU-intensive requests can create real resource pressure for CPU-based autoscaling.
Planned features
- Interactive Streamlit dashboard with workload selection, request-rate controls and start/stop functionality.
- Round-robin and least-connections routing.
- Live application latency, throughput, error rates and routing distribution.
- Independently scalable model server deployments.
- Controlled failure simulation and routing fallback.
- Automated builds from GitHub and environment promotion through OpenChoreo.
OpenChoreo integration
OpenChoreo is the application delivery and management platform, not an application library. Application code remains independent of the platform.
```mermaid
flowchart LR
    E[Experience Plane] -->|Management requests| C[Control Plane]
    S[GitHub] --> W[Workflow Plane]
    E -->|Build request| C
    C -. Coordinates builds .-> W
    W --> I[Container Registry]
    W -. Build result .-> C
    C -->|Reconcile resources| D[Data Plane]
    I -->|Image pull| D
    D -->|Telemetry| O[Observability Plane]
    O --> E
```
Plane	Learning focus
Experience Plane	Project and Component management through Backstage
Control Plane	API requests, controllers, ComponentReleases, ReleaseBindings and RenderedReleases
Workflow Plane	Source checkout, container builds and image publishing
Data Plane	Kubernetes workloads, networking, dependencies and autoscaling
Observability Plane	Logs, metrics, traces and troubleshooting


ModelRoute generates demand and displays application-level performance. OpenChoreo manages the infrastructure, while Kubernetes performs the actual autoscaling and self-healing. The OpenChoreo dashboard is used for infrastructure management and available monitoring views rather than duplicating them in the custom frontend.
Technology stack
Python, FastAPI, Uvicorn, Streamlit, Plotly, HTTPX, asyncio, Docker, Kubernetes, OpenChoreo and GitHub.
Repository structure (planned)
modelroute/
├── frontend/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── router/
│   ├── main.py
│   ├── routing.py
│   ├── workload_generator.py
│   ├── requirements.txt
│   └── Dockerfile
├── model-server/
│   ├── main.py
│   ├── simulator.py
│   ├── requirements.txt
│   └── Dockerfile
├── openchoreo/
└── README.md
Development roadmap
- [ ] Implement and test the synthetic inference simulator.
- [ ] Expose the simulator through a FastAPI model server.
- [ ] Implement the inference router and bounded workload generator.
- [ ] Build the Streamlit dashboard.
- [ ] Containerize and test services locally.
- [ ] Create the project and Components through the OpenChoreo UI.
- [ ] Build and deploy from GitHub using the Workflow Plane.
- [ ] Configure component dependencies and endpoint visibility.
- [ ] Configure health probes and horizontal autoscaling Traits.
- [ ] Explore observability, failure recovery and troubleshooting.
- [ ] Promote releases across development and staging environments.
- [ ] Create a custom ComponentType and Trait.
- [ ] Implement and test a small improvement to OpenChoreo itself.
Demonstration scenarios
Scenario	Expected observation
Increase request rate	Higher CPU utilization and eventual scale-up when HPA thresholds are met
Switch from small to large requests	Greater computational demand per request
Stop workload generation	Lower CPU utilization and eventual scale-down
Delete a model server Pod	Kubernetes creates a replacement Pod
Simulate a provider failure	Router redirects requests to an available provider once fallback is implemented
Trigger a build after a source update	OpenChoreo builds a new container image and delivers the configured release
Promote an existing release	Application runs in another environment with environment-specific configuration


Scope and limitations
- No real LLM inference, GPUs or model training.
- No database, message broker or complex frontend framework.
- Synthetic workloads are not a benchmark of actual LLM or GPU performance.
- Infrastructure metrics and scaling are intended to be real, not simulated dashboard values.
- Build workflows, Streamlit WebSocket routing, autoscaling and observability configuration will be verified against the local OpenChoreo installation.
Getting started
The project is currently in its initial implementation phase. Local setup and OpenChoreo deployment instructions will be added as each component becomes functional.
ModelRoute follows an 80/20 learning approach: keep the application simple and focus on understanding, operating and extending OpenChoreo.