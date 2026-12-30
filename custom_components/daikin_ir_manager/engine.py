"""Independent, serialized state machine. No Home Assistant imports."""

import asyncio
import math
from collections.abc import Awaitable, Callable
from dataclasses import asdict as asdict  # Retain the existing module export.
from dataclasses import dataclass, replace
from typing import Any


class ControlError(ValueError):
    """A command cannot be executed safely."""


@dataclass
class Belief:
    """Last requested state; known is false after uncertain delivery."""

    known: bool = False
    power: bool = False
    mode: str = 'cool'
    temperature: float = 24
    fan: str = 'auto'


class Controller:
    """Serialize requests and validate them against the exact IR profile."""

    def __init__(
        self, profile: dict[str, Any], minimum: float | None = None, maximum: float | None = None
    ) -> None:
        self.profile = profile
        self.meta = profile['metadata']
        self.minimum = float(self.meta['min_temperature'] if minimum is None else minimum)
        self.maximum = float(self.meta['max_temperature'] if maximum is None else maximum)
        if (
            not self.meta['min_temperature']
            <= self.minimum
            <= self.maximum
            <= self.meta['max_temperature']
        ):
            raise ControlError('Limits must fit the selected profile')
        self.lock = asyncio.Lock()
        mode = 'cool' if 'cool' in self.meta['modes'] else self.meta['modes'][0]
        step = float(self.meta['step'])
        initial = (
            self.minimum
            + round((max(self.minimum, min(self.maximum, 24)) - self.minimum) / step) * step
        )
        self.state = Belief(
            mode=mode, temperature=min(self.maximum, initial), fan=self.fans(mode)[0]
        )

    def fans(self, mode: str | None = None) -> list[str]:
        """Return the profile’s original fan keys in deterministic order."""
        fans = self.meta['fans_by_mode'].get(mode or self.state.mode, [])
        return sorted(fans, key=lambda f: (f != 'auto', f))

    def validate(self, state: Belief) -> str:
        """Return the exact command key or reject the unsupported state."""
        if type(state.power) is not bool or state.mode not in self.meta['modes']:
            raise ControlError('Unsupported power or operating mode')
        if state.fan not in self.fans(state.mode):
            raise ControlError('Fan is not available in this mode')
        if (
            not math.isfinite(state.temperature)
            or not self.minimum <= state.temperature <= self.maximum
        ):
            raise ControlError('Temperature is outside configured limits')
        step = float(self.meta['step'])
        if not math.isclose(
            (state.temperature - self.meta['min_temperature']) / step,
            round((state.temperature - self.meta['min_temperature']) / step),
            abs_tol=1e-7,
        ):
            raise ControlError('Temperature is not on a supported step')
        encoded_temperature = self.meta.get('fixed_temperatures', {}).get(
            f'{state.mode}/{state.fan}', state.temperature
        )
        key = f'{state.mode}/{state.fan}/{encoded_temperature:g}'
        if key not in self.profile['commands']:
            raise ControlError('No code exists for this exact combination')
        return key

    async def apply(
        self,
        send: Callable[[str], Awaitable[None]],
        persist: Callable[[Belief], Awaitable[None]],
        **changes: Any,
    ) -> None:
        """Persist uncertainty, send exactly once, then record the requested state."""
        async with self.lock:
            old = self.state
            if not changes:
                return
            # Direct, optimistic IR control. No observed-state prerequisite.
            # Selecting settings requests that operating state immediately.
            candidate = replace(old, known=True, **changes)
            if 'power' not in changes:
                candidate.power = True
            if 'mode' in changes and candidate.fan not in self.fans(candidate.mode):
                candidate.fan = self.fans(candidate.mode)[0]
            key = self.validate(candidate)
            transition = candidate.power != old.power
            if changes:
                raw = self.profile['commands'][key]
                if self.meta['power'] == 'toggle':
                    raw = raw['toggle' if transition or not old.known else 'normal']
                elif not candidate.power:
                    raw = self.profile.get('off_commands', {}).get(
                        key, self.profile['commands']['off']
                    )
                # Persist uncertainty before IO, but never block a later manual
                # request or automatically repeat a possibly delivered toggle.
                self.state = replace(old, known=False)
                await persist(self.state)
                await send(raw)
            await persist(candidate)
            self.state = candidate
