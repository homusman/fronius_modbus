# Fronius Modbus — unavailable MPPT channels without log flooding

Treat SunSpec uint16 `0xffff` as not implemented for each MPPT DC power channel, and the `-32768` scale-factor sentinel as unavailable. Unsupported channels now remain unavailable rather than generating a full error stack every five seconds. Other valid PV channels remain readable. Storage power remains unavailable if a required direction is missing; no unknown value becomes zero. Numeric readings recover normally when valid values return.

Real out-of-range readings still produce a warning without a full stack. The sentinel is typed: a valid 65535 in another field is preserved. No Modbus write behaviour is changed.

Update through HACS and restart Core. Validated with unavailable-channel, real-error, unaffected-PV and recovery regressions.
