# ADR-0009 Local Model Gateway and Routing

**Status** Proposed, pending independent architecture clearance

SandiYudha retains a provider-independent gateway, in-process mock adapter and separate local LiteLLM process. The host authorizes agents and model aliases at composition and checks current policy at dispatch. The active-run registry owns execution budget and evidence. The privacy gate and model registry constrain destination, classification and capability before the adapter receives a request.

F1-A permits only an explicit synthetic demonstration. The host alias is `local-fast`, the proxy served alias is `sandiyudha-synthetic`, and the model behind that served alias is the local synthetic fixture defined by the proxy administrator. Client code cannot use a provider model name as a route. A literal loopback HTTP origin, fixed request paths, bounded exchanges and fail-closed response validation keep the transport small and inspectable.

Proxy process egress requires separate enforcement. Operators should constrain the proxy and its fixture to a shared loopback-only network boundary for synthetic tests. Full inference and organizational data require separately verified privacy and operational controls. See the [F1-A milestone](../milestones/F1_A.md).
