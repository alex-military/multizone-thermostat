"""
PID Controller module (Vendorized).
Source: https://github.com/ScratMan/HASmartThermostat/tree/master/custom_components/smart_thermostat/pid_controller
Original Author: ScratMan / hacker-cb
This file contains the pure mathematical PID calculations.
It uses Time-Proportional dt calculation to natively support irregular sensor updates.
"""
import math
import logging
from time import monotonic, time
from collections import deque, namedtuple

_LOGGER = logging.getLogger(__name__)


# Based on Arduino PID Library
# See https://github.com/br3ttb/Arduino-PID-Library
class PID:
    # Defaults for least-squares derivative over a 15-minute window, bounded to +/-15%
    DEFAULT_DERIVATIVE_WINDOW = 900.0
    MAX_DERIVATIVE = 15.0
    MIN_DERIVATIVE_SAMPLES = 3
    MIN_SPAN_FRACTION = 1.0 / 3.0
    MIN_DERIVATIVE_TEMP_SPAN = 0.105
    INTEGRAL_DEADBAND = 0.03
    OVERSHOOT_BLEED_MIN_THRESHOLD = 0.15
    OVERSHOOT_BLEED_TAU = 120.0
    OVERSHOOT_BLEED_MIN_TAU = 30.0
    error: float

    def __init__(self, kp, ki, kd, ke=0, out_min=float('-inf'), out_max=float('+inf'),
                 sampling_period=0, cold_tolerance=0.3, hot_tolerance=0.3, max_dt=600.0,
                 derivative_window=DEFAULT_DERIVATIVE_WINDOW, derivative_limit=MAX_DERIVATIVE):
        """A proportional-integral-derivative controller.
            :param kp: Proportional coefficient.
            :type kp: float
            :param ki: Integral coefficient.
            :type ki: float
            :param kd: Derivative coefficient.
            :type kd: float
            :param ke: Outdoor temperature compensation coefficient.
            :type ke: float
            :param out_min: Lower output limit.
            :type out_min: float
            :param out_max: Upper output limit.
            :type out_max: float
            :param sampling_period: time period between two PID calculations in seconds
            :type sampling_period: float
            :param cold_tolerance: time period between two PID calculations in seconds
            :type cold_tolerance: float
            :param hot_tolerance: time period between two PID calculations in seconds
            :type hot_tolerance: float
            :param max_dt: Upper bound on dt for integral accumulation in seconds
            :type max_dt: float
            :param derivative_window: Seconds of history used for least-squares derivative slope
            :type derivative_window: float
            :param derivative_limit: Max absolute derivative contribution in output units
            :type derivative_limit: float
        """
        if kp is None:
            raise ValueError('kp must be specified')
        if ki is None:
            raise ValueError('ki must be specified')
        if kd is None:
            raise ValueError('kd must be specified')
        if out_min >= out_max:
            raise ValueError('out_min must be less than out_max')

        self._Kp = kp
        self._Ki = ki
        self._Kd = kd
        self._Ke = ke
        self._out_min = out_min
        self._out_max = out_max
        self._max_dt = float(max_dt)
        self._proportional = 0.0
        self._integral = 0.0
        self._derivative = 0.0
        self._last_set_point = 0
        self._set_point = 0
        self._input = None
        self._input_time = None
        self._last_input = None
        self._last_input_time = None
        self._error = 0
        self._last_error: float | None = None
        self._last_slope: float | None = None
        self._input_diff = 0
        self._dext = 0
        self._dt = 0
        self._last_output = 0
        self._output = 0
        self._raw_output = 0.0
        self._external = 0
        self._mode = 'AUTO'
        self._sampling_period = sampling_period
        self._cold_tolerance = cold_tolerance
        self._hot_tolerance = hot_tolerance
        self._derivative_window = 0.0
        self._derivative_limit = 0.0
        self._history: deque[tuple[float, float]] = deque()
        self.set_derivative_params(window=derivative_window, limit=derivative_limit)

    @property
    def mode(self):
        return self._mode

    @mode.setter
    def mode(self, mode):
        assert mode.upper() in ['AUTO', 'OFF']
        self._mode = mode.upper()

    @property
    def out_max(self):
        return self._out_max

    @out_max.setter
    def out_max(self, out_max):
        self._out_max = out_max

    @property
    def out_min(self):
        return self._out_min

    @out_min.setter
    def out_min(self, out_min):
        self._out_min = out_min

    @property
    def sampling_period(self):
        return self._sampling_period

    @property
    def error(self):
        return self._error

    @property
    def proportional(self):
        return self._proportional

    @property
    def integral(self):
        return self._integral

    @integral.setter
    def integral(self, i):
        assert isinstance(i, (int, float)), "Integral should be a float"
        self._integral = float(i)

    @property
    def derivative(self):
        return self._derivative

    @property
    def external(self):
        return self._external

    @property
    def dt(self):
        return self._dt

    @property
    def output(self):
        return self._output

    @property
    def raw_output(self):
        return self._raw_output

    @property
    def set_point(self):
        return self._set_point

    @property
    def max_dt(self):
        return self._max_dt

    @property
    def last_slope(self) -> float | None:
        """Return latest OLS temperature slope (input units per second) or None."""
        return self._last_slope

    @max_dt.setter
    def max_dt(self, val):
        self._max_dt = float(val)

    @property
    def derivative_window(self):
        """Seconds of history used for the least-squares derivative slope (0 disables D)."""
        return self._derivative_window

    @property
    def derivative_limit(self):
        """Maximum absolute derivative contribution in output units (0 disables D)."""
        return self._derivative_limit

    def set_derivative_params(self, window=None, limit=None):
        """Configure derivative window (seconds) and output limit; ignore invalid values."""
        if isinstance(window, (int, float)) and not isinstance(window, bool) and math.isfinite(window):
            self._derivative_window = max(0.0, float(window))
        if isinstance(limit, (int, float)) and not isinstance(limit, bool) and math.isfinite(limit):
            self._derivative_limit = max(0.0, float(limit))

    def _temperature_slope(self, now):
        """Least-squares slope (input units per second) over the derivative window."""
        window = self._derivative_window
        if window <= 0.0 or now is None or not isinstance(now, (int, float)) or isinstance(now, bool) or not math.isfinite(now):
            return None
        now = float(now)
        history = self._history
        if history and now <= history[-1][0]:
            history[-1] = (now, float(self._input))
        else:
            history.append((now, float(self._input)))
        while history and history[0][0] < now - window:
            history.popleft()
        if len(history) < self.MIN_DERIVATIVE_SAMPLES:
            return None
        if history[-1][0] - history[0][0] < window * self.MIN_SPAN_FRACTION:
            return None
        vals = [v for _, v in history]
        if (max(vals) - min(vals)) <= self.MIN_DERIVATIVE_TEMP_SPAN:
            return 0.0
        n = len(history)
        mean_t = sum(t for t, _ in history) / n
        mean_v = sum(vals) / n
        den = sum((t - mean_t) ** 2 for t, _ in history)
        if den <= 0.0:
            return None
        return sum((t - mean_t) * (v - mean_v) for t, v in history) / den

    def set_pid_param(self, kp=None, ki=None, kd=None, ke=None):
        """Set PID parameters."""
        if kp is not None and isinstance(kp, (int, float)):
            self._Kp = kp
        if ki is not None and isinstance(ki, (int, float)):
            self._Ki = ki
        if kd is not None and isinstance(kd, (int, float)):
            self._Kd = kd
        if ke is not None and isinstance(ke, (int, float)):
            self._Ke = ke

    def clear_samples(self):
        """Clear the samples values and timestamp to restart PID from clean state after
        a switch off of the thermostat"""
        self._input = None
        self._input_time = None
        self._last_input = None
        self._last_input_time = None
        self._last_error = None
        self._last_slope = None
        self._derivative = 0.0
        self._history.clear()
        
    def calc(self, input_val, set_point, input_time=None, last_input_time=None, ext_temp=None):
        """Adjusts and holds the given setpoint.

        Args:
            input_val (float): The input value.
            set_point (float): The target value.
            input_time (float): The timestamp in seconds of the input value to compute dt
            last_input_time (float): The timestamp in seconds of the previous input value to
            compute dt
            ext_temp (float): The outdoor temperature value.

        Returns:
            A value between `out_min` and `out_max`.
        """
        if not math.isfinite(input_val) or not math.isfinite(set_point):
            return self._output, False

        if self._sampling_period != 0 and self._input_time is not None and \
                monotonic() - self._input_time < self._sampling_period:
            return self._output, False  # If last sample is too young, keep last output value

        self._last_input = self._input
        if self._sampling_period == 0:
            self._last_input_time = last_input_time
        else:
            self._last_input_time = self._input_time
        self._last_output = self._output

        # Refresh with actual values
        self._input = input_val
        if self._sampling_period == 0:
            self._input_time = input_time
        else:
            self._input_time = monotonic()
        self._last_set_point = self._set_point
        self._set_point = set_point

        if self.mode == 'OFF':  # If PID is off, simply switch between min and max output
            if input_val <= set_point - self._cold_tolerance:
                self._output = self._out_max
                self._raw_output = self._output
                _LOGGER.debug("PID is off and input lower than set point: heater ON")
                return self._output, True
            elif input_val >= set_point + self._hot_tolerance:
                self._output = self._out_min
                self._raw_output = self._output
                _LOGGER.debug("PID is off and input higher than set point: heater OFF")
                return self._output, True
            else:
                return self._output, False

        # Compute all the working error variables
        self._error = set_point - input_val
        if self._last_input is not None:
            self._input_diff = self._input - self._last_input
        else:
            self._input_diff = 0
        if self._last_input_time is not None:
            self._dt = self._input_time - self._last_input_time
        else:
            self._dt = 0
        if ext_temp is not None and math.isfinite(ext_temp):
            self._dext = set_point - ext_temp
        else:
            self._dext = 0

        # Compensate losses due to external temperature
        self._external = self._Ke * self._dext

        # Compute P and D before integral update for conditional anti-windup
        self._proportional = self._Kp * self._error
        slope = self._temperature_slope(self._input_time)
        self._last_slope = slope
        if slope is None or self._derivative_limit <= 0.0 or (self._last_input is not None and self._dt < 1.0):
            self._derivative = 0.0
        else:
            raw_d = -self._Kd * slope
            self._derivative = max(-self._derivative_limit, min(self._derivative_limit, raw_d))

        if self._last_input_time is None:
            self._last_error = None

        # Anti-windup: conditional trapezoidal integration + integral deadband + back-calculation clamp
        # Reset integral only on large setpoint drop (>= 1.5°C) while preserving
        # steady-state integral on warm-up rises and minor inertia shifts.
        if self._last_set_point is not None and (self._last_set_point - self._set_point) >= 1.5:
            self._integral = 0.0
            pre_backcalc_total = self._proportional + self._integral + self._derivative + self._external
        else:
            dt_int = max(0.0, min(self._dt, self._max_dt))
            avg_error = 0.5 * (self._last_error + self._error) if self._last_error is not None else self._error
            if abs(self._error) < self.INTEGRAL_DEADBAND and abs(avg_error) < self.INTEGRAL_DEADBAND:
                delta_i = 0.0
            else:
                delta_i = self._Ki * avg_error * dt_int
            min_i = self._out_min - self._external
            max_i = self._out_max - self._external
            pre_output = self._proportional + self._integral + self._derivative + self._external
            if not (
                (pre_output >= self._out_max and delta_i > 0)
                or (pre_output <= self._out_min and delta_i < 0 and self._integral <= min_i)
            ):
                self._integral += delta_i

            # Clamp integral to hard output bounds (accounting for external compensation)
            self._integral = max(min(self._integral, max_i), min_i)

            # Accelerated overshoot integral bleed: if room temperature exceeds target
            # beyond hot_tolerance (error <= -bleed_threshold), exponentially bleed
            # positive integral windup so heating/cooling shuts off promptly without
            # disturbing steady-state holding around the setpoint.
            bleed_threshold = max(self.OVERSHOOT_BLEED_MIN_THRESHOLD, float(self._hot_tolerance))
            if self._integral > 0.0 and self._error <= -bleed_threshold and dt_int > 0.0:
                excess = (-self._error) - bleed_threshold
                tau = max(
                    self.OVERSHOOT_BLEED_MIN_TAU,
                    self.OVERSHOOT_BLEED_TAU / (1.0 + excess / 0.3),
                )
                self._integral *= math.exp(-dt_int / tau)

            pre_backcalc_total = self._proportional + self._integral + self._derivative + self._external

            # Back-calculation clamp to prevent residual P+I+D+ext overshoot without inverting sign
            if self._integral > 0.0 and pre_backcalc_total > self._out_max:
                back_max = max(0.0, self._out_max - self._proportional - self._derivative - self._external)
                self._integral = max(min(self._integral, back_max), min_i)
            elif self._integral < 0.0 and pre_backcalc_total < self._out_min:
                back_min = min(0.0, self._out_min - self._proportional - self._derivative - self._external)
                self._integral = min(max(self._integral, back_min), max_i)

        # Compute PID Output
        self._last_error = self._error
        self._raw_output = pre_backcalc_total
        output = self._proportional + self._integral + self._derivative + self._external
        self._output = max(min(output, self._out_max), self._out_min)
        return self._output, True


# Based on a fork of Arduino PID AutoTune Library
# See https://github.com/t0mpr1c3/Arduino-PID-AutoTune-Library
class PIDAutotune:
    """Determines viable parameters for a PID controller.

    Args:
        setpoint (float): The target value.
        out_step (float): The value by which the output will be
            increased/decreased when stepping up/down.
        sampletime (float): The interval between run() calls.
        loockback (float): The reference period for local minima/maxima.
        out_min (float): Lower output limit.
        out_max (float): Upper output limit.
        noiseband (float): Determines by how much the input value must
            overshoot/undershoot the setpoint before the state changes.
        time (function): A function which returns the current time in seconds.
    """
    PIDParams = namedtuple('PIDParams', ['Kp', 'Ki', 'Kd'])

    PEAK_AMPLITUDE_TOLERANCE = 0.05
    STATE_OFF = 'off'
    STATE_RELAY_STEP_UP = 'relay step up'
    STATE_RELAY_STEP_DOWN = 'relay step down'
    STATE_SUCCEEDED = 'succeeded'
    STATE_FAILED = 'failed'

    _tuning_rules = {
        # rule: [Kp_divisor, Ki_divisor, Kd_divisor]
        "ziegler-nichols": [34, 40, 160],
        "tyreus-luyben": [44,  9, 126],
        "ciancone-marlin": [66, 88, 162],
        "pessen-integral": [28, 50, 133],
        "some-overshoot": [60, 40,  60],
        "no-overshoot": [100, 40,  60],
        "brewing": [2.5, 6, 380]
    }

    def __init__(self, out_step=10, lookback=60,
                 out_min=float('-inf'), out_max=float('inf'), noiseband=0.5, time_func=time):
        if out_step < 1:
            raise ValueError('out_step must be greater or equal to 1')
        if out_min >= out_max:
            raise ValueError('out_min must be less than out_max')

        self._time = time_func
        self._sampletime = None
        self._last_sample_time = None
        self._sample_time_calc = []
        self._lookback = lookback
        self._inputs = deque(maxlen=10)
        self._inputs_timestamps = deque(maxlen=10)
        self._setpoint = None
        self._outputstep = out_step
        self._noiseband = noiseband
        self._out_min = out_min
        self._out_max = out_max
        self._state = PIDAutotune.STATE_OFF
        self._peak_timestamps = deque(maxlen=5)
        self._peaks = deque(maxlen=5)
        self._output = 0
        self._last_run_timestamp = 0
        self._peak_type = 0
        self._peak_count = 0
        self._initial_output = 0
        self._induced_amplitude = 0
        self._Ku = 0
        self._Pu = 0

    @property
    def state(self):
        """Get the current state."""
        return self._state

    @property
    def output(self):
        """Get the last output value."""
        return self._output

    @property
    def tuning_rules(self):
        """Get a list of all available tuning rules."""
        return self._tuning_rules.keys()

    @property
    def set_point(self):
        """Get the reference set point"""
        return self._setpoint

    @property
    def sample_time(self):
        """Get the sample time considered"""
        return self._sampletime

    @property
    def peak_count(self):
        """Get the number of peaks found"""
        return self._peak_count

    @property
    def buffer_full(self):
        """Get the filling percentage of the buffer"""
        if self._inputs is None or float(self._inputs.maxlen) == 0:
            return 0
        return len(self._inputs) / float(self._inputs.maxlen)

    @property
    def buffer_length(self):
        """Get the total length of buffer"""
        if self._inputs is None:
            return 0
        return self._inputs.maxlen

    def get_pid_parameters(self, tuning_rule='ziegler-nichols'):
        """Get PID parameters.

        Args:
            tuning_rule (str): Sets the rule which should be used to calculate
                the parameters.
        """
        divisors = self._tuning_rules[tuning_rule]
        kp = self._Ku / divisors[0]
        ki = kp / (max(self._Pu, 0.001) / divisors[1])
        kd = kp * (max(self._Pu, 0.001) / divisors[2])
        return PIDAutotune.PIDParams(kp, ki, kd)

    def run(self, input_val, set_point, now=None):
        """To autotune a system, this method must be called periodically.

        Args:
            input_val (float): The input value.
            set_point (float): The target value to be considered.

        Returns:
            `true` if tuning is finished, otherwise `false`.
        """
        if now is None:
            now = self._time()
        if self._sampletime is None:
            # sample time is not defined, use first 5 temperature samples to measure it.
            if self._last_sample_time is None:
                self._last_sample_time = now
                return False
            self._sample_time_calc.append(now - self._last_sample_time)
            self._last_sample_time = now
            if len(self._sample_time_calc) < self._inputs.maxlen:
                return False
            self._sampletime = sum(self._sample_time_calc[5::]) / len(self._sample_time_calc[5::])
            self._setpoint = set_point
            self._inputs = deque(maxlen=round(self._lookback / self._sampletime))
            self._inputs_timestamps = deque(maxlen=round(self._lookback / self._sampletime))

        if self._state in [PIDAutotune.STATE_OFF, PIDAutotune.STATE_SUCCEEDED,
                           PIDAutotune.STATE_FAILED]:
            self._initTuner(input_val, now)
        elif (now - self._last_run_timestamp) < self._sampletime - 0.90:  # keep a 10% margin
            return False

        # check input and change relay state if necessary
        if (self._state == PIDAutotune.STATE_RELAY_STEP_UP
                and input_val > self._setpoint + self._noiseband):
            self._state = PIDAutotune.STATE_RELAY_STEP_DOWN
            _LOGGER.debug('switched state: %s', self._state)
            _LOGGER.debug('input: %.1f', input_val)
        elif (self._state == PIDAutotune.STATE_RELAY_STEP_DOWN
                and input_val < self._setpoint - self._noiseband):
            self._state = PIDAutotune.STATE_RELAY_STEP_UP
            _LOGGER.debug('switched state: %s', self._state)
            _LOGGER.debug('input: %.1f', input_val)

        # set output
        if (self._state == PIDAutotune.STATE_RELAY_STEP_UP):
            self._output = self._initial_output + self._outputstep
        elif self._state == PIDAutotune.STATE_RELAY_STEP_DOWN:
            self._output = self._initial_output - self._outputstep

        # respect output limits
        self._output = min(self._output, self._out_max)
        self._output = max(self._output, self._out_min)

        # identify peaks
        is_max = True
        is_min = True

        for val in self._inputs:
            is_max = is_max and (input_val >= val)
            is_min = is_min and (input_val <= val)

        self._inputs.append(input_val)
        self._inputs_timestamps.append(now)
        self._last_run_timestamp = now

        # we don't want to trust the maxes or mins until the input array is full
        if len(self._inputs) < self._inputs.maxlen:
            return False

        return self.analysis()
        # increment peak count and record peak time for maxima and minima


    def _initTuner(self, inputValue, timestamp):
        self._peak_type = 0
        self._peak_count = 0
        self._output = 0
        self._initial_output = 0
        self._Ku = 0
        self._Pu = 0
        self._inputs.clear()
        self._peaks.clear()
        self._peak_timestamps.clear()
        # self._peak_timestamps.append(timestamp)
        self._state = PIDAutotune.STATE_RELAY_STEP_UP

    def analysis(self):
        self._peak_count = 0
        self._peak_type = 0
        self._peaks.clear()
        self._peak_timestamps.clear()
        for index in range(self._inputs.maxlen):
            input_val = self._inputs[index]
            now = self._inputs_timestamps[index]
            # identify peaks
            is_max = True
            is_min = True

            for val in self._inputs:
                is_max = is_max and (input_val >= val)
                is_min = is_min and (input_val <= val)

            # increment peak count and record peak time for maxima and minima
            inflection = False

            # peak types:
            # -1: minimum
            # +1: maximum
            if is_max:
                if self._peak_type == -1:
                    inflection = True
                self._peak_type = 1
            elif is_min:
                if self._peak_type == 1:
                    inflection = True
                self._peak_type = -1

            # update peak times and values
            if inflection:
                self._peak_count += 1
                self._peaks.append(input_val)
                self._peak_timestamps.append(now)
                _LOGGER.debug('found peak: %.1f', input_val)
                _LOGGER.debug('peak count: %i', self._peak_count)

            # check for convergence of induced oscillation
            # convergence of amplitude assessed on last 4 peaks (1.5 cycles)
            self._induced_amplitude = 0

            if inflection and (self._peak_count > 4):
                abs_max = self._peaks[-2]
                abs_min = self._peaks[-2]
                for i in range(0, len(self._peaks) - 2):
                    self._induced_amplitude += abs(self._peaks[i] - self._peaks[i+1])
                    abs_max = max(self._peaks[i], abs_max)
                    abs_min = min(self._peaks[i], abs_min)

                self._induced_amplitude /= 6.0

                # check convergence criterion for amplitude of induced oscillation
                if self._induced_amplitude < 0.0001:
                    self._induced_amplitude = 0.0001
                
                amplitude_dev = ((0.5 * (abs_max - abs_min) - self._induced_amplitude)
                                 / self._induced_amplitude)

                _LOGGER.debug('amplitude: %.2f', self._induced_amplitude)
                _LOGGER.debug('amplitude deviation: %.2f', amplitude_dev)

                if amplitude_dev < PIDAutotune.PEAK_AMPLITUDE_TOLERANCE:
                    self._state = PIDAutotune.STATE_SUCCEEDED

            # if the autotune has not already converged
            # terminate after 10 cycles
            if self._peak_count >= 20:
                self._output = 0
                self._state = PIDAutotune.STATE_FAILED
                return True

            if self._state == PIDAutotune.STATE_SUCCEEDED:
                self._output = 0

                # calculate ultimate gain
                self._Ku = 4.0 * self._outputstep / (self._induced_amplitude * math.pi)

                # calculate ultimate period in seconds
                period1 = self._peak_timestamps[3] - self._peak_timestamps[1]
                period2 = self._peak_timestamps[4] - self._peak_timestamps[2]
                self._Pu = 0.5 * (period1 + period2)
                return True
        return False
