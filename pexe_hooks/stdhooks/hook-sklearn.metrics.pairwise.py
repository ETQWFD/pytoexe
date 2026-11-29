# ------------------------------------------------------------------
# Copyright (c) 2022 pexe Development Team.
#
# This file is distributed under the terms of the GNU General Public
# License (version 2.0 or later).
#
# The full license is available in LICENSE, distributed with
# this software.
#
# SPDX-License-Identifier: GPL-2.0-or-later
# ------------------------------------------------------------------

# Required by scikit-learn 1.1.0
from pexe.utils.hooks import is_module_satisfies

if is_module_satisfies("scikit-learn >= 1.1.0"):
    hiddenimports = [
        'sklearn.utils._heap',
        'sklearn.utils._sorting',
        'sklearn.utils._vector_sentinel',
    ]
