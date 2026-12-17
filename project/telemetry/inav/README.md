---
title: INAV Firmware Choices
---
# INAV firmware choices

The drone now runs **INAV 9.1.0** (configured with INAV Configurator 9.1.1) on a custom **`ODDITYRCF7AIO`** target, with its board alignment and accelerometer calibration verified on the bench.

**Reasoning of choices of Embedded Operating System:**

**Ardupilot** can’t run on the drone. The drone board’s chip, the STM32F722RET6, has 512 KB of internal flash. This is insufficient for running Ardupilot’s most trimmed-down builds for small boards, which require at least 1 MB.

**Betaflight** was a possible choice, but one that we eventually decided against. Ultimately, it has a different focus, best on manually piloted drones. It lacks support for the ThoneFlow-3901U optical flow sensor, and for Optical flow position hold, mandating that all of the information regarding it be fully handled off-drone.

**INAV** bears greater similarities to the usage of PX4, that we’ll use for flight simulation, diminishing the sim-to-reality gap compared to Betaflight.  
It boasts onboard barometer altitude hold, controlled emergency landing on radio loss, and optical flow support, which natively requires a rangefinder, but software workarounds exist. The support for the specific ThoneFlow protocol requires a test, and might require using the WiFi module to translate the data.

No target existed for our specific build, so we took a very similar F7 from Aocorda, **AOCODARCF722AIO**, and changed its info regarding **gyro alignment** (`CW180_DEG` → `CW90_DEG`, a yaw correction of \-90°), **led pins** (LEDs PA4 → PA14 (LED0) & PA13 (LED1)), and the sensor scale (250 → 179\)

**Software setup steps and challenges:**

**Betaflight backup** on ver 4.5.1 (build key a72a9e7809ef36ab0db31291e4b21362). Its diff all and CLI outputs (version, status, serial, resource, aux, get vbat, get failsafe, get pinio, get msp\_override) were saved as a fallback.

Update of **Radio Controller Firmware** to Queen Anne’s Revenge (09/02/2026), and **ExpressLRS** to version 4.1.0.

**Killswitch setup** on ARM on channel 5 (AUX1), and PREARM on channel 6 (AUX2), active in a high range for these two state switches, expected to hit 2000 (1700-2100 \= armed), with a prearm timeout of 3 seconds (INAV default is 10\)

Recorded **Electronic Speed Controller** (Bluejay) settings, which required battery power, to guarantee the right orientation for motor spin in the INAV configuration.

**Betaflight's board alignment** and the physical mounting did not agree with INAV measurements. This was fixed with the Sensors tab readings after some trial and error. 

For **INAV axis calibration,** it accepts positions up to about 33° off, so "recognized" does not mean correct. The values were originally very off, so we continuously recalibrated until all three acc gain values (for accelerometer’s gravity measurements) sat near 4096 (X 4096 Y 4098 Z 4095\)

The original **custom INAV target** had a bug regarding the gyro, present only in the 9.1.0 version of the Aocoda base target. This was found by comparing branches, as it was not on the 10.0.0 version.

**Settings found in the diff that mattered for INAV:**

| Betaflight setting | Value | Meaning |
| :---- | :---- | :---- |
| align\_board\_yaw | 135 | Board rotation in the frame; turned out not to describe this drone correctly in INAV |
| motor\_output\_reordering | 2,3,0,1 | Motor 1 on PB0, 2 on PB1, 3 on PB4, 4 on PB5 (checked in Betaflight source) |
| yaw\_motors\_reversed | ON | Props-out |
| motor\_pwm\_protocol | DSHOT300 | ESC protocol |
| motor\_poles | 12 | For RPM data |
| vtx\_power | 5 | 1.3 W, far too high for the cage |
| ARM on AUX1 (ch5), PREARM and ANGLE on AUX2 | (modes) | Two-switch arming interlock |
| failsafe\_procedure | DROP, 1.5 s guard | Disarm on radio loss. (Betaflight values, for comparison. Our INAV values: DROP after 0.5 s) | 
| msp\_override\_failsafe | OFF | Wi-Fi path cannot keep the drone flying on radio loss |
| vbat\_warning\_cell\_voltage / vbat\_min\_cell\_voltage | 3.50 V / 3.30 V | With 100% sag compensation |
## Files

- The custom target build and every configuration backup (INAV `diff all` of 26 Oct and 11 Dec 2026, the Betaflight 4.5.1 fallback, the accelerometer calibration): [`project/hardware/flight-controller/`](../../hardware/flight-controller/).
- What ROS needs from INAV to fly the drone, a proposal checked in the sim but not on the drone yet: [`INAV_for_ROS_flight.txt`](../../hardware/flight-controller/INAV_for_ROS_flight.txt). Why each line is there: [Sim airframes and INAV](../../../docs/SIM_Airframes_INAV.md#what-the-sim-found-for-the-real-drone).
- Later INAV changes, such as MSP RC OVERRIDE on Nov 17: [FC config of Nov 17](../../logs/measurements/inav_rc_override/fc_config_2026-11-17/README.md).
- `msp/captures/`: real MSP replies recorded from the drone (`flat_still`, `tilted`, `flow_moving`, `radio_off`), saved with `msp_bench.py --capture <state>` (`make capture STATE=...`; the first ones were made with `msp_inventory.py`, now removed). The telemetry tests replay them, and `drone_fc_bridge/test/data/` holds copies for the C++ tests.
- `msp/rates/`: MSP reply rates measured with the old `msp_inventory.py rate` (kept for comparison; `msp_bench.py` measures rates now).
- Radio, arming and failsafe setup: [ELRS guide](../../../docs/ELRS_Guide.md). Talking to INAV over Wi-Fi: [ESP12 setup](../README.md).

# Tags

#firmware

# Sprint

[Sprint 1](../../../docs/sprints/sprint_1.md)