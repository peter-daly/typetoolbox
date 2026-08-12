---
name: using-typetoolbox
description: Use the typetoolbox Python library to inspect runtime generic type bindings, resolve TypeVars, and discover concrete generic implementations. Apply when writing, reviewing, debugging, or explaining Python code that uses typetoolbox, GenericTypeMap, get_generic_mapping, resolve_typevars, or specialization discovery.
---

# Using typetoolbox

Use `typetoolbox` to inspect and resolve Python generic types at runtime. Its largest current feature is `GenericTypeMap` from `typetoolbox.generics`, which recovers the visible bindings between a generic class's `TypeVar`s and their specialized values. Supporting APIs resolve nested type expressions and discover concrete implementations.

## Map TypeVars with `GenericTypeMap`

Import stable APIs from their module:

```python
from typing import Generic, TypeVar

from typetoolbox.generics import GenericTypeMap

T = TypeVar("T")
U = TypeVar("U")


class Pair(Generic[T, U]):
    pass


class IntStrPair(Pair[int, str]):
    pass


mapping = GenericTypeMap(IntStrPair)

assert mapping[T] is int
assert mapping["U"] is str
assert dict(mapping.items()) == {"T": int, "U": str}
assert mapping.is_mapping_specialized()
```

Pass a generic class or parameterized alias directly to `GenericTypeMap`. Use `TypeVar` keys in code that already has the variables available; use string keys only when integrating with reflection or metadata. Treat the returned map as read-only.

Check `is_mapping_generic()` before assuming every value is concrete. An unspecialized or partially specialized input can retain unresolved `TypeVar` values:

```python
partial = GenericTypeMap(Pair[int, U])

assert partial[T] is int
assert partial[U] is U
assert partial.is_mapping_generic()
```

## Accept classes, aliases, and instances

Use `get_generic_mapping(...)` at API boundaries where the caller may provide either a type or an instance. It returns an existing map unchanged and uses an instance's `__orig_class__` when Python preserved one:

```python
from typetoolbox.generics import get_generic_mapping

pair = Pair[int, str]()
mapping = get_generic_mapping(pair)

assert mapping[T] is int
assert mapping[U] is str
```

Do not claim that an instance's type arguments can always be recovered. Python erases them when neither `__orig_class__` nor a specialized class hierarchy retains the information.

## Resolve nested annotations

Use `resolve_typevars(...)` to substitute mapped variables recursively inside type expressions:

```python
from typetoolbox.generics import resolve_typevars

resolved = resolve_typevars(dict[T, list[U]], IntStrPair)
assert resolved == dict[int, list[str]]
```

Pass either a `GenericTypeMap`, class, alias, or instance as the mapping source. Leave `strict=False` when unresolved variables should remain in the result. Set `strict=True` when an incomplete mapping is an error; handle the resulting `ValueError`.

## Discover concrete implementations

Use discovery only when the task needs to find subclasses of a generic base:

- Use `inspect_specializations(Base)` for `SpecializationInfo` records containing the implementation, resolved alias, ordered arguments, mapping, and generic status.
- Use `find_specializations(Base)` when only concrete implementation classes are needed.
- Use `find_specializations_by_args(Base, args)` for an exact resolved-argument tuple.
- Use `build_specialization_index(Base)` for repeated lookup by argument tuple.
- Pass `include_generic=True` to `inspect_specializations` only when partially specialized subclasses matter.

Prefer `inspect_specializations` when filtering on more than the resolved arguments because its `where` predicate receives a `SpecializationInfo`. The `where` predicate on `find_specializations` receives only the resolved argument tuple.

## Follow these constraints

- Require Python 3.10 or newer.
- Preserve unresolved variables rather than inventing concrete bindings.
- Account for mappings being keyed internally by `TypeVar.__name__`; avoid relying on distinct same-named `TypeVar`s in one hierarchy.
- On Python 3.13 or newer, allow unspecialized parameters with PEP 696 defaults to resolve to those defaults; explicit specialization takes precedence.
