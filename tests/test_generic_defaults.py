import sys
from typing import Any

import pytest

from typetoolbox.generics import GenericTypeMap, get_generic_type

pytestmark = pytest.mark.skipif(
    sys.version_info < (3, 13),
    reason="PEP 696 type parameter defaults require Python 3.13+",
)


if sys.version_info >= (3, 13):
    pep696_types: dict[str, Any] = {}
    exec(
        """
class Defaulted[T = str]:
    pass

class Specialized(Defaulted[int]):
    pass

class Unresolved[T]:
    pass

class Pair[T, U = list[T]]:
    pass

class FullyDefaulted[T = str, U = list[T]]:
    pass

class DefaultedBase[A]:
    pass

class DefaultedMiddle[B = str](DefaultedBase[B]):
    pass

class DefaultedLeaf[C = bytes](DefaultedMiddle[C]):
    pass

class NestedDefaultBase[A]:
    pass

class NestedDefaultMiddle[B = str](NestedDefaultBase[list[B]]):
    pass
""",
        pep696_types,
    )
else:
    pep696_types = {}

Defaulted: Any = pep696_types.get("Defaulted")
Specialized: Any = pep696_types.get("Specialized")
Unresolved: Any = pep696_types.get("Unresolved")
Pair: Any = pep696_types.get("Pair")
FullyDefaulted: Any = pep696_types.get("FullyDefaulted")
DefaultedMiddle: Any = pep696_types.get("DefaultedMiddle")
DefaultedLeaf: Any = pep696_types.get("DefaultedLeaf")
NestedDefaultMiddle: Any = pep696_types.get("NestedDefaultMiddle")


def test_default_resolves_for_unspecialized_class_and_instance():
    class_mapping = GenericTypeMap(Defaulted)
    instance_mapping = GenericTypeMap(get_generic_type(Defaulted()))

    assert class_mapping["T"] is str
    assert instance_mapping["T"] is str


def test_explicit_specialization_overrides_default():
    assert GenericTypeMap(Defaulted[int])["T"] is int
    assert GenericTypeMap(Specialized)["T"] is int


def test_typevar_without_default_remains_unresolved():
    typevar = Unresolved.__parameters__[0]
    mapping = GenericTypeMap(Unresolved)

    assert mapping["T"] is typevar
    assert mapping.is_mapping_generic() is True


def test_default_referencing_earlier_parameter_resolves_recursively():
    t_typevar = Pair.__parameters__[0]

    unresolved_mapping = GenericTypeMap(Pair)
    specialized_mapping = GenericTypeMap(Pair[int])

    assert unresolved_mapping["T"] is t_typevar
    assert unresolved_mapping["U"] == list[t_typevar]
    assert unresolved_mapping.is_mapping_generic() is True
    assert specialized_mapping["T"] is int
    assert specialized_mapping["U"] == list[int]
    assert specialized_mapping.is_mapping_specialized() is True


def test_multiple_defaults_resolve_transitively():
    mapping = GenericTypeMap(FullyDefaulted)

    assert mapping["T"] is str
    assert mapping["U"] == list[str]
    assert mapping.is_mapping_generic() is False
    assert mapping.is_mapping_specialized() is True


def test_inherited_typevar_chain_closes_through_default():
    middle_mapping = GenericTypeMap(DefaultedMiddle)
    leaf_mapping = GenericTypeMap(DefaultedLeaf)

    assert dict(middle_mapping.items()) == {"A": str, "B": str}
    assert middle_mapping.is_mapping_specialized() is True
    assert dict(leaf_mapping.items()) == {"A": bytes, "B": bytes, "C": bytes}
    assert leaf_mapping.is_mapping_specialized() is True


def test_nested_inherited_mapping_closes_through_default():
    mapping = GenericTypeMap(NestedDefaultMiddle)

    assert mapping["A"] == list[str]
    assert mapping["B"] is str
    assert mapping.is_mapping_specialized() is True
