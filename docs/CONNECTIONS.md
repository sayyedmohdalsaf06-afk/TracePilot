# Local endpoint connections

In the local dashboard, open Connections, enter an application name and local HTTP URL, and select Test connection. Save the connection and use Collect evidence to create an investigation from the observed status and timing.

This is an evidence-only HTTP check. A successful response does not prove that the application is healthy, and an unsuccessful response does not establish its cause. The probe does not read the response body, use credentials or follow redirects. URLs are restricted to loopback addresses and may not include query parameters or fragments. Saved investigations remain available if a connection is deleted through the API.

SlotSync's dedicated integration remains available and collects additional filtered local access evidence. The Connections page does not automatically discover services or collect application logs.

The local API is a single shared workspace without login. Keep it bound to localhost; accounts and per-user isolation are not implemented.
