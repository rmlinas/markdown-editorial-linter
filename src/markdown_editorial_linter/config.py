from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from yaml.nodes import MappingNode


class ConfigError(ValueError):
    """Raised when a rules file cannot be read or does not match the schema."""


@dataclass(frozen=True)
class EditorialConfig:
    forbidden_phrases: tuple[str, ...] = ()
    max_sentence_words: int | None = None
    require_single_h1: bool = False
    no_heading_skips: bool = False


_ALLOWED_KEYS = {
    "forbidden_phrases",
    "max_sentence_words",
    "require_single_h1",
    "no_heading_skips",
}
_MAX_CONFIG_BYTES = 65536
_MAX_SENTENCE_WORDS = 100000


class _SafeLoader(yaml.SafeLoader):
    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict[Any, Any]:
        if isinstance(node, MappingNode):
            seen: set[Any] = set()
            constructor: Any = self
            for key_node, _ in node.value:
                key = constructor.construct_object(key_node, deep=False)
                try:
                    duplicate = key in seen
                    seen.add(key)
                except TypeError as error:
                    raise ConfigError("YAML mapping keys must be scalar") from error
                if duplicate:
                    raise ConfigError("Duplicate YAML mapping keys are not allowed")
        return super().construct_mapping(node, deep=deep)


def empty_config() -> EditorialConfig:
    return EditorialConfig()


def _mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigError(f"{name} must be a mapping")
    if any(not isinstance(key, str) for key in value):
        raise ConfigError(f"{name} keys must be strings")
    return value


def _unknown(data: dict[str, Any], allowed: set[str], name: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ConfigError(f"Unknown {name} key: {unknown[0]!r}")


def _string(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ConfigError(f"{name} must be a non-empty string")
    return value.strip()


def _boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ConfigError(f"{name} must be boolean")
    return value


def _integer(value: Any, name: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ConfigError(f"{name} must be an integer from {minimum} to {maximum}")
    return value


def parse_config_mapping(data: Any) -> EditorialConfig:
    if data is None:
        return empty_config()
    root = _mapping(data, "configuration")
    _unknown(root, {"editorial"}, "configuration")
    if "editorial" not in root:
        return empty_config()
    section = _mapping(root["editorial"], "editorial")
    _unknown(section, _ALLOWED_KEYS, "editorial")
    phrases: list[str] = []
    if "forbidden_phrases" in section:
        items = section["forbidden_phrases"]
        if not isinstance(items, list):
            raise ConfigError("editorial.forbidden_phrases must be a list")
        for index, item in enumerate(items):
            phrases.append(_string(item, f"editorial.forbidden_phrases[{index}]"))
    maximum = None
    if "max_sentence_words" in section:
        maximum = _integer(
            section["max_sentence_words"],
            "editorial.max_sentence_words",
            1,
            _MAX_SENTENCE_WORDS,
        )
    require_single_h1 = False
    if "require_single_h1" in section:
        require_single_h1 = _boolean(section["require_single_h1"], "editorial.require_single_h1")
    no_heading_skips = False
    if "no_heading_skips" in section:
        no_heading_skips = _boolean(section["no_heading_skips"], "editorial.no_heading_skips")
    return EditorialConfig(
        forbidden_phrases=tuple(phrases),
        max_sentence_words=maximum,
        require_single_h1=require_single_h1,
        no_heading_skips=no_heading_skips,
    )


def parse_config_text(text: str) -> EditorialConfig:
    loader = _SafeLoader(text)
    try:
        data = loader.get_single_data()
    except ConfigError:
        raise
    except yaml.YAMLError as error:
        raise ConfigError("Configuration is not valid safe YAML") from error
    finally:
        loader.dispose()
    return parse_config_mapping(data)


def load_config(path: Path | None) -> EditorialConfig:
    if path is None:
        return empty_config()
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise ConfigError("Configuration file could not be read") from error
    if len(raw) > _MAX_CONFIG_BYTES:
        raise ConfigError("Configuration file exceeds 65536 bytes")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ConfigError("Configuration is not valid UTF-8") from error
    return parse_config_text(text)
