from locust import HttpUser, between, task


class ApiRootUser(HttpUser):
    host = "http://127.0.0.1:8000"
    wait_time = between(1, 3)

    @task
    def read_api_root(self) -> None:
        with self.client.get("/", name="GET /", catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"Unexpected status: {response.status_code}")
                return

            try:
                payload = response.json()
            except ValueError:
                response.failure("Response was not valid JSON")
                return

            if payload.get("message") != "Price Alerts API is running":
                response.failure("Unexpected API root response")
