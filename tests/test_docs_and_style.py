"""The package keeps its own documentation rules (see SPEC.md, section 6)."""
import importlib
import inspect
import pkgutil

import instagraph

MODULES = [importlib.import_module(f"instagraph.{m.name}")
           for m in pkgutil.iter_modules(instagraph.__path__)]


def public_objects():
    for module in MODULES:
        yield module.__name__, module
        for name, obj in vars(module).items():
            if name.startswith("_") or getattr(obj, "__module__", None) != module.__name__:
                continue
            if inspect.isfunction(obj) or inspect.isclass(obj):
                yield f"{module.__name__}.{name}", obj
                if inspect.isclass(obj):
                    for attr, member in vars(obj).items():
                        if attr.startswith("_"):
                            continue
                        member = getattr(member, "fget", member)
                        if inspect.isfunction(member) or isinstance(member, classmethod):
                            yield f"{module.__name__}.{name}.{attr}", getattr(member, "__func__", member)


def test_every_public_object_has_a_docstring_with_examples():
    missing = [name for name, obj in public_objects()
               if inspect.ismodule(obj) is False and "Examples" not in (inspect.getdoc(obj) or "")]
    assert not missing, f"no 'Examples' section in: {missing}"


def test_every_module_has_a_docstring():
    assert all(module.__doc__ for module in MODULES)


def test_private_helpers_have_a_summary_line():
    missing = []
    for module in MODULES:
        for name, obj in vars(module).items():
            if (name.startswith("_") and not name.startswith("__") and inspect.isfunction(obj)
                    and obj.__module__ == module.__name__ and not obj.__doc__):
                missing.append(f"{module.__name__}.{name}")
    assert not missing, missing
