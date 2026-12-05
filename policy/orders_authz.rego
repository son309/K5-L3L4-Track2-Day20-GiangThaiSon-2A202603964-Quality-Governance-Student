package orders_authz

import rego.v1

default allow := false

known_principal if {
    is_object(input.principal)
    is_string(input.principal.principal_id)
    input.principal.principal_id != ""
    input.principal.principal_id == input.request.principal_id
}

reason := "UNKNOWN_PRINCIPAL" if {
    not known_principal
} else := "ROLE_DENIED" if {
    object.get(input.principal, "role", null) != "agent"
} else := "ACTION_DENIED" if {
    object.get(input.request, "action", null) != "read"
} else := "RESOURCE_DENIED" if {
    object.get(input.request, "resource", null) != "orders_agent"
} else := "REGION_DENIED" if {
    not object.get(input.principal, "region", null) in {"NORTH", "CENTRAL", "SOUTH"}
} else := "REGION_DENIED" if {
    object.get(input.request, "region", null) != input.principal.region
} else := "ALLOW_REGION"

allow if reason == "ALLOW_REGION"

region := input.principal.region if allow
