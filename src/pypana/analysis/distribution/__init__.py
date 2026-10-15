from pypana.analysis.distribution.loghyperbolicmode import (
    LogHyperbolicMode as LogHyperbolicMode,
)
from pypana.analysis.distribution.lognormalmode import LogNormalMode as LogNormalMode
from pypana.analysis.distribution.logspacemode import LogSpaceMode
from pypana.analysis.distribution.mixture import MixtureFit
from pypana.analysis.distribution.skewloglaplacemode import (
    SkewLogLaplaceMode as SkewLogLaplaceMode,
)
from pypana.analysis.distribution.weibullmode import WeibullMode as WeibullMode

type DistributionFit = LogSpaceMode | MixtureFit
