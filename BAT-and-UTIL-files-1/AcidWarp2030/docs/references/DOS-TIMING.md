# Verified DOS timing

The preserved source, executable and original ZIP are in [archive/dos-4.10](../../archive/dos-4.10). The maintained SDL-derived source is in [src/upstream](../../src/upstream).

The original author's DOS archive was retrieved from https://www.noah.org/acidwarp/acidwarp.zip.

ACIDWARP.H identifies version 4.10. INT_HOOK.C sets NUM_BACKGROUND_REPS to 1 and newTickFreqHz to NORMAL_DOS_TICK_FREQ. No other source assignment changes it. The normal branch programs a zero PIT divisor, which represents 65536, and calls the palette function once per interrupt. Using the source's 1193180 Hz PIT constant gives 18.2064819 palette updates per second, or 54.925493 ms each.

The SDL source in src/upstream/acidwarp.c instead sets ROTATION_DELAY to 30000 microseconds, or about 33.333 updates per second. AcidWarp2030 v1.7.0 defaults to the verified DOS interval for all decade profiles and keeps presentation timing separate.
