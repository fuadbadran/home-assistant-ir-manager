"""Independent, serialized state machine. No Home Assistant imports."""
import asyncio
from dataclasses import asdict, dataclass, replace
import math

class ControlError(ValueError):
    """A command cannot be executed safely."""

@dataclass
class Belief:
    known: bool = False
    power: bool = False
    mode: str = 'cool'
    temperature: float = 24
    fan: str = 'auto'

class Controller:
    def __init__(self, profile, minimum=None, maximum=None):
        self.profile = profile
        self.meta = profile['metadata']
        self.minimum = float(self.meta['min_temperature'] if minimum is None else minimum)
        self.maximum = float(self.meta['max_temperature'] if maximum is None else maximum)
        if not self.meta['min_temperature'] <= self.minimum <= self.maximum <= self.meta['max_temperature']:
            raise ControlError('Limits must fit the selected profile')
        self.lock = asyncio.Lock()
        mode = 'cool' if 'cool' in self.meta['modes'] else self.meta['modes'][0]
        step=float(self.meta['step'])
        initial=self.minimum+round((max(self.minimum,min(self.maximum,24))-self.minimum)/step)*step
        self.state = Belief(mode=mode, temperature=min(self.maximum,initial),fan=self.fans(mode)[0])

    def fans(self, mode=None):
        fans = self.meta['fans_by_mode'].get(mode or self.state.mode, [])
        return sorted(fans, key=lambda f: (f != 'auto', f))

    def validate(self, state):
        if type(state.power) is not bool or state.mode not in self.meta['modes']:
            raise ControlError('Unsupported power or operating mode')
        if state.fan not in self.fans(state.mode):
            raise ControlError('Fan is not available in this mode')
        if not math.isfinite(state.temperature) or not self.minimum <= state.temperature <= self.maximum:
            raise ControlError('Temperature is outside configured limits')
        step = float(self.meta['step'])
        if not math.isclose((state.temperature-self.meta['min_temperature'])/step,round((state.temperature-self.meta['min_temperature'])/step),abs_tol=1e-7):
            raise ControlError('Temperature is not on a supported step')
        encoded_temperature=self.meta.get('fixed_temperatures',{}).get(f'{state.mode}/{state.fan}',state.temperature)
        key = f'{state.mode}/{state.fan}/{encoded_temperature:g}'
        if key not in self.profile['commands']:
            raise ControlError('No code exists for this exact combination')
        return key

    async def resync(self, *, power, mode, temperature, fan, persist):
        async with self.lock:
            candidate = Belief(True,power,mode,float(temperature),fan)
            self.validate(candidate)
            await persist(candidate)
            self.state = candidate

    async def forget(self, persist):
        async with self.lock:
            self.state = replace(self.state, known=False)
            await persist(self.state)

    async def apply(self, send, persist, **changes):
        async with self.lock:
            old = self.state
            if not old.known:
                raise ControlError('Open Settings and save whether the AC is currently on or off first')
            candidate = replace(old, **changes)
            if 'mode' in changes and candidate.fan not in self.fans(candidate.mode):
                candidate.fan = self.fans(candidate.mode)[0]
            key = self.validate(candidate)
            transition = candidate.power != old.power
            changed = candidate != old
            if transition or (candidate.power and changed):
                raw = self.profile['commands'][key]
                if self.meta['power'] == 'toggle':
                    raw = raw['toggle' if transition else 'normal']
                elif not candidate.power:
                    raw = self.profile['commands']['off']
                # Persist uncertainty BEFORE network IO. Timeout/cancellation cannot
                # leave a trusted power toggle belief on disk or in memory.
                self.state = replace(old, known=False)
                await persist(self.state)
                await send(raw)
            await persist(candidate)
            self.state = candidate

    async def test(self, send, persist):
        """One deliberate profile test; never an automatic profile sweep."""
        async with self.lock:
            candidate = replace(self.state,power=True)
            key = self.validate(candidate)
            raw = self.profile['commands'][key]
            if self.meta['power'] == 'toggle':
                raw = raw['normal']  # AC must already be ON for DAIKIN64 testing.
            self.state = replace(self.state, known=False)
            await persist(self.state)
            await send(raw)

