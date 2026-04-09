from typing import Dict


class _MockGPIOBackend:
    BCM = "BCM"
    OUT = "OUT"
    HIGH = 1
    LOW = 0

    def setwarnings(self, _value: bool) -> None:
        return

    def setmode(self, _mode: str) -> None:
        return

    def setup(self, _pin: int, _mode: str) -> None:
        return

    def output(self, _pin: int, _value: int) -> None:
        return

    def cleanup(self) -> None:
        return


try:
    import RPi.GPIO as _GPIO  # type: ignore
except Exception:  # pragma: no cover - platform dependent
    _GPIO = _MockGPIOBackend()


class GPIOController:
    def __init__(self, enabled: bool, led_pin: int, fan_pin: int):
        self.enabled = enabled
        self.led_pin = led_pin
        self.fan_pin = fan_pin
        self.state: Dict[str, bool] = {"led": False, "fan": False}
        self._initialized = False

        if self.enabled:
            self._initialize()

    def _initialize(self) -> None:
        _GPIO.setwarnings(False)
        _GPIO.setmode(_GPIO.BCM)
        _GPIO.setup(self.led_pin, _GPIO.OUT)
        _GPIO.setup(self.fan_pin, _GPIO.OUT)
        self._initialized = True

    def set_led(self, on: bool) -> None:
        self._set_output(self.led_pin, "led", on)

    def set_fan(self, on: bool) -> None:
        self._set_output(self.fan_pin, "fan", on)

    def _set_output(self, pin: int, label: str, on: bool) -> None:
        self.state[label] = on
        if not self.enabled or not self._initialized:
            return

        _GPIO.output(pin, _GPIO.HIGH if on else _GPIO.LOW)

    def cleanup(self) -> None:
        if self.enabled and self._initialized:
            _GPIO.cleanup()
            self._initialized = False
