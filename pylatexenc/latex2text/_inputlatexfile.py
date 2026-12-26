# -*- coding: utf-8 -*-
#
# The MIT License (MIT)
# 
# Copyright (c) 2021 Philippe Faist
# 
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
# 
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
# 
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
#


# Internal module. Internal API may move, disappear or otherwise change at any
# time and without notice.

import os.path

import logging
logger = logging.getLogger(__name__)


def read_latex_file(tex_input_directory, strict_input, fn):

    dirfull = os.path.realpath(tex_input_directory)

    # Try the name as given, then with an extension added.  Each name is
    # resolved and checked separately: 'link.tex' can be a symlink leading out
    # of the directory even if 'link' looks harmless because it doesn't exist.
    # The check comes before testing whether the file exists, so that the result
    # doesn't reveal which files exist elsewhere.
    for ext in ('', '.tex', '.latex'):

        fnfull = os.path.realpath(os.path.join(tex_input_directory, fn + ext))

        if strict_input:
            # make sure that the input file is strictly within dirfull, and
            # didn't escape with '../..' tricks or via symlinks.
            #
            # Compare full path components, not simply the string prefix;
            # otherwise a sibling directory whose name merely begins with the
            # name of the mandated directory (say, "dir-evil" next to "dir")
            # would be accepted.  This is what the trailing path separator is
            # for; os.path.join() adds it only if needed, i.e., not if dirfull
            # is the root directory.
            #
            # Resolve the path once more to see that nothing is left to resolve:
            # if there is a symlink that points to itself, then several python
            # versions don't resolve the rest of the path, so that
            # 'loop/../link.tex' gives the path of the symlink 'link.tex' and
            # not that of the file it points to.
            if ( (fnfull != dirfull
                  and not fnfull.startswith(os.path.join(dirfull, '')))
                 or os.path.realpath(fnfull) != fnfull ):
                logger.warning(
                    "Can't access path '%s' leading outside of mandated directory "
                    "[strict input mode]",
                    fn
                )
                return ''

        if os.path.exists(fnfull):
            break

    if not os.path.isfile(fnfull):
        logger.warning("Error, file doesn't exist: '%s'", fn)
        return ''

    logger.debug("Reading input file %r", fnfull)

    try:
        with open(fnfull) as f:
            return f.read()
    except IOError as e:
        logger.warning("Error, can't access '%s': %s", fn, e)
        return ''
