# PAFPlayer display v1.0.1

Adds on-screen target address, retry count and HTTP/transport failure details.
COM5 reports the target URL, ESP error, HTTP status, received byte count and
response completion on failed requests. Wi-Fi address acquisition logs the
device address and gateway. Disconnects log the Wi-Fi reason code.
Malformed status JSON produces a distinct diagnostic.

The observed v1.0.0 device repeatedly timed out opening a connection.
The configured target and responding PC address were both 192.168.0.17:666.
Windows firewall inspection returned Access denied. Remote reachability remains
unverified until a successful device request.

The app binary is written at 0x10000 using the existing v1.0.0 partition layout.
The build passed the 3 MB app partition size check.
