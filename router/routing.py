import os

MODEL_SERVERS = [
    {
        "name": "model-a",
        "url": os.getenv(
            "MODEL_A_URL",
            "http://localhost:8000"
        )
    },
    {
        "name": "model-b",
        "url": os.getenv(
            "MODEL_B_URL",
            "http://localhost:8001"
        )
    }
]
class RoundRobinRouter:

    def __init__(self, servers):
        self.servers = servers
        self.current_index = 0

    def select_server(self):
        server = self.servers[self.current_index]

        self.current_index = (
            self.current_index + 1
        ) % len(self.servers)

        return server

class LeastConnectionsRouter:

    def __init__(self, servers):
        self.servers = servers

        self.active_requests = {
            server["name"]: 0
            for server in servers
        }
    
    def select_server(self):
        server = min(
            self.servers,
            key=lambda s: self.active_requests[s["name"]]
        )

        self.active_requests[server["name"]] += 1

        return server

    def release_server(self, server):
        self.active_requests[server["name"]] -= 1

if __name__ == "__main__":
    router = RoundRobinRouter(MODEL_SERVERS)

    for i in range(6):
        server = router.select_server()
        print(f"Request {i + 1}: {server}")