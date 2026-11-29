#-----------------------------------------------------------------------------
# Copyright (c) 2024, pexe Development Team.
#
# Distributed under the terms of the GNU General Public License (version 2
# or later) with exception for distributing the bootloader.
#
# The full license is in the file COPYING.txt, distributed with this software.
#
# SPDX-License-Identifier: (GPL-2.0-or-later WITH Bootloader-exception)
#-----------------------------------------------------------------------------

from pexe.utils.hooks.qt import add_qt6_dependencies

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)

# These dependencies cannot seem to be inferred from linked libraries.
hiddenimports += ['PySide6.QtQuickWidgets', 'PySide6.QtGraphs']
