import json

from spiritus.agents.adapters.opencode.providers import set_default_model


def test_model_change_updates_inherited_agents_preserving_independent_models(tmp_path):
    path = tmp_path / "opencode.json"
    path.write_text(json.dumps({
        "model": "provider/old",
        "agent": {
            "default": {"model": "provider/old"},
            "specialist": {"model": "provider/specialist"},
            "implicit": {},
        },
    }), encoding="utf-8")

    set_default_model(tmp_path, "provider", "new")

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["model"] == "provider/new"
    assert payload["agent"]["default"]["model"] == "provider/new"
    assert payload["agent"]["specialist"]["model"] == "provider/specialist"
    assert payload["agent"]["implicit"] == {}
