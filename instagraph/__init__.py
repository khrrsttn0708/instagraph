"""instagraph - social network analysis of Instagram followers and following.

Load the "Followers and following" data exports of you and your friends and
find friends, fans, shared friends and whom you can get to know through whom.

Examples
--------
>>> from instagraph import SocialGraph
>>> from instagraph.datasets import sample_export_path
>>> g = SocialGraph()
>>> _ = g.add_export(sample_export_path("anna"), owner="anna")
>>> _ = g.add_export(sample_export_path("max"), owner="max")
>>> len(g.friends_through("max", via="anna"))
56

Modules
-------
loader      reading exports (zip / folder / JSON) and saving them
graph       SocialGraph - the analysis
report      UserSummary and PairReport result objects
stats       statistics with numpy / pandas / scipy
plots       matplotlib pictures
privacy     anonymizing real data
datasets    built-in sample data
validation  input checks and the ``@usernames`` decorator
"""

__version__ = "1.1.0"

from .graph import SocialGraph
from .loader import Export, ExportError, IncompleteExportWarning, load_export, save_export
from .privacy import anonymize
from .report import PairReport, UserSummary
from .validation import UnknownUserError

__all__ = [
    "SocialGraph",
    "Export",
    "ExportError",
    "IncompleteExportWarning",
    "UnknownUserError",
    "load_export",
    "save_export",
    "anonymize",
    "PairReport",
    "UserSummary",
    "__version__",
]
