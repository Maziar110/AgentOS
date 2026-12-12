"""Root-field inspection for the GraphQL endpoint gates.

Two gates need to know what an operation asks for before any
resolver runs:

- The setup gate in ``app/main.py``: pre-setup, REST only allows
  ``GET /admin/setup/status`` and ``POST /admin/setup``, so GraphQL
  only allows ``setupStatus`` and ``completeSetup``. Everything else
  stays 409 SETUP_REQUIRED, exactly as REST.
- The context getter in ``app/graphql/context.py``: when guest mode
  is off, an unauthenticated request normally 401s before resolvers
  run, which would lock out the sign-in mutations themselves. An
  operation made only of pre-auth fields (sign-in, sign-up, the 2FA
  challenge, refresh, setup, demo chat) resolves as the guest user
  instead, and each resolver enforces its own rules from there.

The check is narrow on purpose: the document is parsed, the root
fields of the selected operation are collected (fragments expanded),
and every one of them must be on the allowlist. Anything unparsable,
or any field off the list, fails closed.
"""

from graphql import (
    FieldNode,
    FragmentDefinitionNode,
    FragmentSpreadNode,
    InlineFragmentNode,
    OperationDefinitionNode,
    parse,
)

# Fields reachable before first-run setup completes. Mirrors the two
# REST exceptions in the setup gate, nothing more: REST does not
# allow auth calls pre-setup either.
PRE_SETUP_FIELDS = frozenset({"setupStatus", "completeSetup"})

# Fields a caller with no session may run. These are the GraphQL
# twins of the public REST entry points (auth, setup, demo chat).
# Signed-in-only fields are not here: twoFactorSetup and
# twoFactorVerifySetup are, because REST accepts them with a login
# challenge token instead of a session, and the resolver checks the
# challenge exactly as REST does.
PRE_AUTH_FIELDS = frozenset(
    {
        "setupStatus",
        "completeSetup",
        "localSignin",
        "localSignup",
        "firebaseSignin",
        "refreshSession",
        "twoFactorChallenge",
        "twoFactorSetup",
        "twoFactorVerifySetup",
        "demoChat",
        "demoWorkspace",
        "ssoConfig",
    }
)


def root_field_names(
    query: str | None, operation_name: str | None = None
) -> set[str] | None:
    """Root field names of one operation, or None if unparsable.

    ``operation_name`` picks the operation when the document carries
    several; without it, a document with more than one operation is
    rejected (None) rather than guessed at, matching how the
    executor would refuse it anyway.
    """
    if not query or not query.strip():
        return None
    try:
        document = parse(query)
    except Exception:
        return None
    operations = [
        d for d in document.definitions if isinstance(d, OperationDefinitionNode)
    ]
    fragments = {
        d.name.value: d
        for d in document.definitions
        if isinstance(d, FragmentDefinitionNode)
    }
    if operation_name:
        selected = [
            op for op in operations if op.name and op.name.value == operation_name
        ]
        if len(selected) != 1:
            return None
        operation = selected[0]
    elif len(operations) == 1:
        operation = operations[0]
    else:
        return None

    names: set[str] = set()

    def walk(selection_set, seen_fragments: frozenset) -> bool:
        for selection in selection_set.selections:
            if isinstance(selection, FieldNode):
                names.add(selection.name.value)
            elif isinstance(selection, InlineFragmentNode):
                if not walk(selection.selection_set, seen_fragments):
                    return False
            elif isinstance(selection, FragmentSpreadNode):
                fragment = fragments.get(selection.name.value)
                if fragment is None or selection.name.value in seen_fragments:
                    return False
                if not walk(
                    fragment.selection_set,
                    seen_fragments | {selection.name.value},
                ):
                    return False
            else:
                return False
        return True

    if not walk(operation.selection_set, frozenset()):
        return None
    return names or None


def operation_fields_allowed(
    query: str | None,
    operation_name: str | None,
    allowed: frozenset,
) -> bool:
    """True only when every root field is on the allowlist."""
    names = root_field_names(query, operation_name)
    return names is not None and names <= allowed
