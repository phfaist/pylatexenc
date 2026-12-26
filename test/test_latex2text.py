
# -*- coding: utf-8 -*-

from __future__ import unicode_literals, print_function

import unittest

import sys
import re
import os
import os.path
import shutil
import tempfile
import unicodedata
import datetime
import logging

from pylatexenc.latexwalker import LatexWalker
from pylatexenc.latex2text import (
    LatexNodes2Text, MacroTextSpec, get_default_latex_context_db
)


class TestLatexNodes2Text(unittest.TestCase):

    def __init__(self, *args, **kwargs):
        super(TestLatexNodes2Text, self).__init__(*args, **kwargs)
        self.maxDiff = None

    def test_basic(self):

        self.assertEqual(
            LatexNodes2Text().nodelist_to_text(LatexWalker(r'\textbf{A}').get_latex_nodes()[0]),
            'A'
        )

        latex = r'''\textit{hi there!} This is {\em an equation}:
\begin{equation}
    x + y i = 0
\end{equation}

where $i$ is the ``imaginary unit.''
'''
        self.assertEqualUpToWhitespace(
            LatexNodes2Text().nodelist_to_text(LatexWalker(latex).get_latex_nodes()[0]),
            u'''hi there! This is an equation:

    x + y i = 0

where i is the “imaginary unit.”
'''
        )
        self.assertEqualUpToWhitespace(
            LatexNodes2Text(math_mode='with-delimiters').nodelist_to_text(LatexWalker(latex).get_latex_nodes()[0]),
            u'''hi there! This is an equation:
\\begin{equation}
    x + y i = 0
\\end{equation}
where $i$ is the “imaginary unit.”
'''
        )

        self.assertEqual(
            LatexNodes2Text().nodelist_to_text(LatexWalker(latex).get_latex_nodes()[0]),
            LatexNodes2Text().latex_to_text(latex)
        )

    def test_accents(self):
        self.assertEqual(
            LatexNodes2Text().nodelist_to_text(LatexWalker(r"Fran\c cais").get_latex_nodes()[0]),
            '''Fran\N{LATIN SMALL LETTER C WITH CEDILLA}ais'''
        )
        self.assertEqual(
            LatexNodes2Text().nodelist_to_text(LatexWalker(r"Fr\'en{\'{e}}tique").get_latex_nodes()[0]),
            '''Fr\N{LATIN SMALL LETTER E WITH ACUTE}n\N{LATIN SMALL LETTER E WITH ACUTE}tique'''
        )
        self.assertEqual(
            LatexNodes2Text(math_mode='with-delimiters')
            .nodelist_to_text(LatexWalker(r"$1 \not= 2$").get_latex_nodes()[0]),
            '''$1 {} 2$'''.format(unicodedata.normalize('NFC', "=\N{COMBINING LONG SOLIDUS OVERLAY}"))
        )

    def test_accents_nested(self):
        acute = "\N{COMBINING ACUTE ACCENT}"
        grave = "\N{COMBINING GRAVE ACCENT}"
        circumflex = "\N{COMBINING CIRCUMFLEX ACCENT}"
        for latex, text in (
                # several characters in the argument
                (r"\^{ab}", "\N{LATIN SMALL LETTER A WITH CIRCUMFLEX}b" + circumflex),
                (r"\^{a b}", "\N{LATIN SMALL LETTER A WITH CIRCUMFLEX} "
                 + circumflex + "b" + circumflex),
                # one accent per character, the inner accent comes first
                (r"\'{\`{x}}", "x" + grave + acute),
                (r"\`{\'{x}}", "x" + acute + grave),
                (r"\'{\'{x}}", "x" + acute + acute),
                (r"\^{\'{\`{x}}}", "x" + grave + acute + circumflex),
                (r"\^{\'{x}y}", "x" + acute + circumflex + "\N{LATIN SMALL LETTER Y WITH CIRCUMFLEX}"),
                (r"$\hat{\vec{x}}$",
                 "x\N{COMBINING RIGHT ARROW ABOVE}" + circumflex),
                # combinations that exist as a single character
                (r"\'{\^{e}}", "\N{LATIN SMALL LETTER E WITH CIRCUMFLEX AND ACUTE}"),
                (r"\^{\d{e}}", "\N{LATIN SMALL LETTER E WITH CIRCUMFLEX AND DOT BELOW}"),
                (r"\d{\^{e}}", "\N{LATIN SMALL LETTER E WITH CIRCUMFLEX AND DOT BELOW}"),
                # dotless i and j
                (r"\'{\i}", "\N{LATIN SMALL LETTER I WITH ACUTE}"),
                (r"\^{\j}", "\N{LATIN SMALL LETTER J WITH CIRCUMFLEX}"),
                (r"\'{\`{\i}}", "\N{LATIN SMALL LETTER I WITH GRAVE}" + acute),
                # combining marks that are written directly in the input
                ("\\'{x" + grave + "}", "x" + grave + acute),
                ("\\^{e\N{COMBINING DOT BELOW}}",
                 "\N{LATIN SMALL LETTER E WITH CIRCUMFLEX AND DOT BELOW}"),
                # no character in front of the combining marks
                ("\\'{" + grave + "}", grave + acute),
                ("\\'{" + grave + circumflex + "x}",
                 grave + circumflex + acute + "x" + acute),
        ):
            self.assertEqual(LatexNodes2Text().latex_to_text(latex), text)

    def test_accents_nested_output_size(self):
        # the length must not double at each level
        acute = "\N{COMBINING ACUTE ACCENT}"
        self.assertEqual(
            LatexNodes2Text().latex_to_text(r"\'{" * 12 + "x" + "}" * 12),
            "x" + acute * 12
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text(r"\'{" * 12 + "xy" + "}" * 12),
            "x" + acute * 12 + "\N{LATIN SMALL LETTER Y WITH ACUTE}" + acute * 11
        )
        # also if there is no character that carries the accents
        self.assertEqual(
            LatexNodes2Text().latex_to_text(r"\'{" * 12 + acute + "}" * 12),
            acute * 13
        )

    def test_accents_many_combining_marks(self):
        acute = "\N{COMBINING ACUTE ACCENT}"
        dotbelow = "\N{COMBINING DOT BELOW}"
        circumflex = "\N{COMBINING CIRCUMFLEX ACCENT}"
        # composing also sorts the marks, a dot below comes first
        self.assertEqual(
            LatexNodes2Text().latex_to_text("\\^{x" + (acute + dotbelow)*15 + "}"),
            "x" + dotbelow*15 + acute*15 + circumflex
        )
        # this is not done for more than 30 marks because it can take very long
        self.assertEqual(
            LatexNodes2Text().latex_to_text("\\^{x" + (acute + dotbelow)*16 + "}"),
            "x" + (acute + dotbelow)*16 + circumflex
        )


    def test_keep_braced_groups(self):
        self.assertEqual(
            LatexNodes2Text(keep_braced_groups=True)
            .nodelist_to_text(
                LatexWalker(
                    r"\textit{Voil\`a du texte}. Il est \'{e}crit {en fran{\c{c}}ais}"
                ).get_latex_nodes()[0]
            ),
            '''Voil\N{LATIN SMALL LETTER A WITH GRAVE} du texte. Il est \N{LATIN SMALL LETTER E WITH ACUTE}crit {en fran\N{LATIN SMALL LETTER C WITH CEDILLA}ais}'''
        )

        self.assertEqual(
            LatexNodes2Text(keep_braced_groups=True, keep_braced_groups_minlen=4)
            .nodelist_to_text(LatexWalker(r"A{XYZ}{ABCD}").get_latex_nodes()[0]),
            '''AXYZ{ABCD}'''
        )
        self.assertEqual(
            LatexNodes2Text(keep_braced_groups=True, keep_braced_groups_minlen=0)
            .nodelist_to_text(LatexWalker(r"{A}{XYZ}{ABCD}").get_latex_nodes()[0]),
            '''{A}{XYZ}{ABCD}'''
        )

    #
    # Handling of spaces
    #

    def test_spaces_strictlatex(self):

        def do_test(tex, uni, math_mode=None):
            kwargs = {}
            if math_mode is not None:
                kwargs['math_mode'] = math_mode
            self.assertEqual(
                LatexNodes2Text(strict_latex_spaces=True, **kwargs).latex_to_text(tex),
                uni,
                msg="For TeX=r'{}'".format(tex)
            )

        # from https://github.com/phfaist/pylatexenc/issues/11

        from itertools import combinations_with_replacement
        chars = ((r'\"{o} ', 'ö '),
                 (r'{\"o} ', 'ö '),
                 (r'\L ', 'Ł'),
                 (r'{\L} ', 'Ł '),
                 ('u ', 'u '))

        for cc in combinations_with_replacement(chars, 3):
            ttex, uuni = list(zip(*cc))

            tex = ''.join(ttex).strip()
            uni = ''.join(uuni).strip()

            do_test(tex, uni)

        # from https://github.com/phfaist/pylatexenc/issues/15

        do_test(r'$\alpha$ $\beta$ $\gamma$', r'$\alpha$ $\beta$ $\gamma$', math_mode='verbatim')
        do_test(r'$\gamma$ detector', r'$\gamma$ detector', math_mode='verbatim')
        do_test(r'$\gamma$ $\gamma$ coincidence', r'$\gamma$ $\gamma$ coincidence',
                math_mode='verbatim')


    def test_spaces_strictlatex_options(self):

        def do_test(tex, uni, strict_latex_spaces=None, keep_comments=None, **kwargs):
            self.assertEqual(
                LatexNodes2Text(strict_latex_spaces=strict_latex_spaces,
                                keep_comments=keep_comments,
                                **kwargs)
                .latex_to_text(tex, **kwargs),
                uni
            )

        testlatex = r'''{A} {B} \L \AA xyz:
inline math $\alpha\beta \gamma = x + i y$
line with comment % comment here
	  indented line.
\begin{equation}
    \zeta = a + i b
\end{equation}
the end.'''

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ = x + i y
line with comment % comment here
	  indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces=False, keep_comments=True)

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ = x + i y
line with comment 
	  indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces=False, keep_comments=False)

        do_test(testlatex, r'''ABŁÅ xyz:
inline math αβγ = x + i y
line with comment % comment here
	  indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces='based-on-source', keep_comments=True)
        do_test(testlatex, r'''ABŁÅ xyz:
inline math αβγ = x + i y
line with comment 
	  indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces='based-on-source', keep_comments=False)

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ = x + i y
line with comment % comment here
	  indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces='macros', keep_comments=True)

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ = x + i y
line with comment 
	  indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces='macros', keep_comments=False)

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ = x + i y
line with comment % comment here
indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces='except-in-equations', keep_comments=True)

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ = x + i y
line with comment indented line.

    ζ = a + i b

the end.''',
                strict_latex_spaces='except-in-equations', keep_comments=False)

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ= x + i y
line with comment % comment here
indented line.

    ζ= a + i b

the end.''',
                strict_latex_spaces=True, keep_comments=True)

        do_test(testlatex, r'''A B ŁÅxyz:
inline math αβγ= x + i y
line with comment indented line.

    ζ= a + i b

the end.''',
                strict_latex_spaces=True, keep_comments=False)


    def test_spaces_basedonsource(self):

        # from https://github.com/phfaist/pylatexenc/issues/11 --- earlier
        # behavior is called 'based-on-source' in pylatexenc 2.x

        def do_test(tex, uni):
            self.assertEqual(
                LatexNodes2Text(strict_latex_spaces='based-on-source').latex_to_text(tex),
                uni,
                msg="For TeX=r'{}'".format(tex)
            )

        do_test(r'\"{o} \"{o} \"{o}', 'ööö')
        do_test(r'\"{o} \"{o} {\"o}', 'ööö')
        do_test(r'\"{o} \"{o} \L', 'ööŁ')
        do_test(r'\"{o} \"{o} {\L}', 'ööŁ')
        do_test(r'\"{o} \"{o} u', 'öö u')
        do_test(r'\"{o} {\"o} {\"o}', 'ööö')
        do_test(r'\"{o} {\"o} \L', 'ööŁ')
        do_test(r'\"{o} {\"o} {\L}', 'ööŁ')
        do_test(r'\"{o} {\"o} u', 'öö u')
        do_test(r'\"{o} \L \L', 'öŁŁ') #
        do_test(r'\"{o} \L {\L}', 'öŁŁ') #
        do_test(r'\"{o} \L u', 'öŁ u')
        do_test(r'\"{o} {\L} {\L}', 'öŁŁ')
        do_test(r'\"{o} {\L} u', 'öŁ u')
        do_test(r'\"{o} u u', 'ö u u')
        do_test(r'{\"o} {\"o} {\"o}', 'ööö')
        do_test(r'{\"o} {\"o} \L', 'ööŁ')
        do_test(r'{\"o} {\"o} {\L}', 'ööŁ')
        do_test(r'{\"o} {\"o} u', 'öö u')
        do_test(r'{\"o} \L \L', 'öŁŁ') #
        do_test(r'{\"o} \L {\L}', 'öŁŁ') #
        do_test(r'{\"o} \L u', 'öŁ u')
        do_test(r'{\"o} {\L} {\L}', 'öŁŁ')
        do_test(r'{\"o} {\L} u', 'öŁ u')
        do_test(r'{\"o} u u', 'ö u u')
        do_test(r'\L \L \L', 'ŁŁŁ') #
        do_test(r'\L \L {\L}', 'ŁŁŁ') #
        do_test(r'\L \L u', 'ŁŁ u') #
        do_test(r'\L {\L} {\L}', 'ŁŁŁ') #
        do_test(r'\L {\L} u', 'ŁŁ u') #
        do_test(r'\L u u', 'Ł u u')
        do_test(r'{\L} {\L} {\L}', 'ŁŁŁ')
        do_test(r'{\L} {\L} u', 'ŁŁ u')
        do_test(r'{\L} u u', 'Ł u u')
        do_test(r'u u u', 'u u u')



    def test_spacing_specials(self):

        self.assertEqualUpToWhitespace(
            LatexNodes2Text().latex_to_text(
                r"""``Hello,'' \emph{she} said."""
            ),
            r"""“Hello,” she said."""
        )




    def test_input(self):
        latex = r'''ABCDEF fdksanfkld safnkd anfklsa

\input{test_input_1.tex}

MORENKFDNSN'''
        correct_text = r'''ABCDEF fdksanfkld safnkd anfklsa

hi there! This is an equation:

    x + y i = 0

where i is the imaginary unit.

MORENKFDNSN'''

        testdir = os.path.realpath(os.path.abspath(os.path.dirname(__file__)))

        l2t = LatexNodes2Text()
        l2t.set_tex_input_directory(testdir)

        output = l2t.nodelist_to_text(LatexWalker(latex).get_latex_nodes()[0])

        self.assertEqualUpToWhitespace(
            output,
            correct_text
        )

        latex = r'''ABCDEF fdksanfkld safnkd anfklsa

\input{test_input_1}

MORENKFDNSN'''

        self.assertEqualUpToWhitespace(
            l2t.nodelist_to_text(LatexWalker(latex).get_latex_nodes()[0]),
            correct_text
        )

        latex = r'''ABCDEF fdksanfkld safnkd anfklsa

\input{../test_input_1}

MORENKFDNSN'''

        correct_text_unsafe = correct_text # as before
        correct_text_safe = r'''ABCDEF fdksanfkld safnkd anfklsa

MORENKFDNSN'''

        # make sure that the \input{} directive failed to include the file.
        l2t = LatexNodes2Text()
        l2t.set_tex_input_directory(os.path.join(testdir, 'dummy'))
        self.assertEqualUpToWhitespace(
            l2t.nodelist_to_text(LatexWalker(latex).get_latex_nodes()[0]),
            correct_text_safe
        )
        # but without the strict_input flag, it can access it.
        l2t.set_tex_input_directory(os.path.join(testdir, 'dummy'), strict_input=False)
        self.assertEqualUpToWhitespace(
            l2t.nodelist_to_text(LatexWalker(latex).get_latex_nodes()[0]),
            correct_text_unsafe
        )

    def _make_input_dirs(self):
        # Create a temporary directory with the following contents and return
        # its path; 'dir' is meant to be used as the input directory.
        #
        #     dir/inside.tex
        #     dir/sub/
        #     dir-other/secret.tex
        #     outside/secret.tex
        #     outside/secret.latex
        #     outside/noext
        #
        tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmpdir)
        os.mkdir(os.path.join(tmpdir, 'dir'))
        os.mkdir(os.path.join(tmpdir, 'dir', 'sub'))
        os.mkdir(os.path.join(tmpdir, 'dir-other'))
        os.mkdir(os.path.join(tmpdir, 'outside'))
        for fn, contents in (
                (os.path.join('dir', 'inside.tex'), 'INSIDE'),
                (os.path.join('dir-other', 'secret.tex'), 'SECRET'),
                (os.path.join('outside', 'secret.tex'), 'SECRET'),
                (os.path.join('outside', 'secret.latex'), 'SECRET'),
                (os.path.join('outside', 'noext'), 'SECRET'),
        ):
            with open(os.path.join(tmpdir, fn), 'w') as f:
                f.write(contents)
        return tmpdir

    def _symlink_or_skip(self, target, linkname):
        try:
            os.symlink(target, linkname)
        except (AttributeError, NotImplementedError, OSError):
            self.skipTest("cannot create symbolic links here")

    def _input_to_text(self, tmpdir, fn, **kwargs):
        l2t = LatexNodes2Text()
        l2t.set_tex_input_directory(os.path.join(tmpdir, 'dir'), **kwargs)
        return l2t.latex_to_text(r'\input{' + fn + '}')

    def test_input_strict_symlink_to_file_outside(self):
        tmpdir = self._make_input_dirs()
        for ext in ('.tex', '.latex'):
            self._symlink_or_skip(
                os.path.join(tmpdir, 'outside', 'secret' + ext),
                os.path.join(tmpdir, 'dir', 'link-' + ext[1:] + ext)
            )
            for fn in ('link-' + ext[1:] + ext, 'link-' + ext[1:]):
                self.assertEqual(self._input_to_text(tmpdir, fn), '')
                # without strict_input, the link is followed
                self.assertEqual(
                    self._input_to_text(tmpdir, fn, strict_input=False),
                    'SECRET'
                )

    def test_input_strict_symlink_to_directory_outside(self):
        tmpdir = self._make_input_dirs()
        self._symlink_or_skip(os.path.join(tmpdir, 'outside'),
                              os.path.join(tmpdir, 'dir', 'linkdir'))
        for fn in ('linkdir/secret.tex', 'linkdir/secret', 'linkdir/noext',
                   'sub/../linkdir/secret'):
            self.assertEqual(self._input_to_text(tmpdir, fn), '')
            self.assertEqual(
                self._input_to_text(tmpdir, fn, strict_input=False),
                'SECRET'
            )

    def test_input_strict_symlink_inside(self):
        tmpdir = self._make_input_dirs()
        self._symlink_or_skip('inside.tex', os.path.join(tmpdir, 'dir', 'link1.tex'))
        self._symlink_or_skip('inside.tex', os.path.join(tmpdir, 'dir', 'link2.latex'))
        self._symlink_or_skip('inside.tex', os.path.join(tmpdir, 'dir', 'link3'))
        self._symlink_or_skip(os.pardir, os.path.join(tmpdir, 'dir', 'sub', 'up'))
        for fn in ('inside.tex', 'inside', 'link1.tex', 'link1', 'link2.latex', 'link2',
                   'link3', 'sub/up/inside.tex', 'sub/up/inside', 'sub/up/link1'):
            self.assertEqual(self._input_to_text(tmpdir, fn), 'INSIDE')
            self.assertEqual(
                self._input_to_text(tmpdir, fn, strict_input=False),
                'INSIDE'
            )

    def test_input_strict_symlink_does_not_reveal_existence(self):
        # Two links, to a file that exists and to one that doesn't.  Next to
        # each there is a regular file that would be used if the link were
        # simply considered as missing.
        tmpdir = self._make_input_dirs()
        for name, target in (('probe1', 'noext'), ('probe2', 'missing')):
            self._symlink_or_skip(os.path.join(tmpdir, 'outside', target),
                                  os.path.join(tmpdir, 'dir', name))
            with open(os.path.join(tmpdir, 'dir', name + '.tex'), 'w') as f:
                f.write('FALLBACK')
            self.assertEqual(self._input_to_text(tmpdir, name), '')

    def test_input_strict_symlink_loop(self):
        # 'loop' points to itself; several python versions (at least up to 3.12)
        # give up resolving the path there and don't resolve what comes after
        # it.  With python 3.13 or later, which resolves the rest of the path,
        # this test cannot detect that the check for this case is missing.
        tmpdir = self._make_input_dirs()
        self._symlink_or_skip('loop', os.path.join(tmpdir, 'dir', 'loop'))
        self._symlink_or_skip(os.path.join(tmpdir, 'outside', 'secret.tex'),
                              os.path.join(tmpdir, 'dir', 'link.tex'))
        self._symlink_or_skip('loop/../link.tex',
                              os.path.join(tmpdir, 'dir', 'link2.tex'))
        for fn in ('loop/../link.tex', 'loop/../link', 'loop/../link2.tex',
                   'loop/../link2', 'loop'):
            self.assertEqual(self._input_to_text(tmpdir, fn), '')

    def test_input_strict_sibling_directory(self):
        # 'dir-other' is not inside of 'dir', even though its name starts the
        # same way
        tmpdir = self._make_input_dirs()
        for fn in ('../dir-other/secret.tex', '../dir-other/secret',
                   os.path.join(tmpdir, 'dir-other', 'secret.tex')):
            self.assertEqual(self._input_to_text(tmpdir, fn), '')
            self.assertEqual(
                self._input_to_text(tmpdir, fn, strict_input=False),
                'SECRET'
            )

    def test_input_strict_filesystem_root(self):
        # the root directory is the one whose path ends with a path separator
        tmpdir = os.path.realpath(self._make_input_dirs())
        l2t = LatexNodes2Text()
        l2t.set_tex_input_directory(os.path.splitdrive(tmpdir)[0] + os.sep)
        self.assertEqual(
            l2t.read_input_file(os.path.join(tmpdir, 'dir', 'inside')),
            'INSIDE'
        )


    def test_mathmodes_00(self):
        latex = r"""
If $\alpha=1$ and \(\beta=2\), then
\[
  \beta=2\alpha\ ,
\]
or, equivalently,
$$ \alpha = \frac1{\beta}\ .$$
"""
        correct_text = r"""
If α=1 and β=2, then

    β=2α ,

or, equivalently,

    α = 1/β .

"""
        l2t = LatexNodes2Text(math_mode='text')
        self.assertEqualUpToWhitespace(
            l2t.latex_to_text(latex),
            correct_text
        )

    def test_mathmodes_01(self):
        latex = r"""
If $\alpha=1$ and \(\beta=2\), then
\[
  \beta=2\alpha\ ,
\]
or, equivalently,
$$ \alpha = \frac1{\beta}\ .$$
"""
        correct_text = r"""
If $α=1$ and \(β=2\), then
\[
    β=2α ,
\]
or, equivalently,
$$
    α = 1/β .
$$
"""
        l2t = LatexNodes2Text(math_mode='with-delimiters')
        self.assertEqualUpToWhitespace(
            l2t.latex_to_text(latex),
            correct_text
        )

    def test_mathmodes_02(self):
        latex = r"""
If $\alpha=1$ and \(\beta=2\), then
\[
  \beta=2\alpha\ ,
\]
or, equivalently,
$$ \alpha = \frac1{\beta}\ .$$
"""

        l2t = LatexNodes2Text(math_mode='verbatim')
        self.assertEqualUpToWhitespace(
            l2t.latex_to_text(latex),
            latex # math stays verbatim
        )


    #
    # test text filling etc.
    #

    def test_text_filling(self):

        self.assertEqual(
            LatexNodes2Text(fill_text=20, strict_latex_spaces=True).latex_to_text(
                r"""
Hello world.  This   is
some weirdly formatted \textbf{text} which
will appear much    better after running latex2text."""
            ),
r"""Hello world.  This
is some weirdly
formatted text which
will appear much
better after running
latex2text."""
        )

    def test_text_filling_InitEndPar(self):

        self.assertEqual(
            LatexNodes2Text(fill_text=True, strict_latex_spaces=True).latex_to_text(
                r"""

  Hello \emph{world}.  % comment
more text.

"""
            ),
            "\n\nHello world. more text.\n\n"
        )


        self.assertEqual(
            LatexNodes2Text(fill_text=True, strict_latex_spaces=True).latex_to_text(
                r"""
  Hello \emph{world}.  % comment
more text.

"""
            ),
            "Hello world. more text.\n\n"
        )


    def test_empty_pars(self):

        self.assertEqual(
            LatexNodes2Text(fill_text=10, strict_latex_spaces=True).latex_to_text(
                r"""
A car once was very fast.

Another car came by.  And then some space:



Note the few space tokens in the otherwise empty line above.
"""
            ),
r"""A car once
was very
fast.

Another
car came
by.  And
then some
space:

Note the
few space
tokens in
the
otherwise
empty line
above. """
        )




    #
    # test replacement strings
    #


    def test_repl_item(self):

        # exact replacement text may change in the future (e.g. within
        # {enumerate} environments)

        self.assertEqual(
            LatexNodes2Text().latex_to_text(
                r"""
\begin{itemize}
\item First item
\item[b] The item ``B''
\item Last item
\end{itemize}
""".strip()
            ),
            r"""

  * First item

  b The item “B”

  * Last item
"""
        )

    def test_repl_placeholders(self):

        # environments that are currently replaced by a dummy placeholder

        # --- these environments are now approximated as of pylatexenc 2.8 ---
        #for env in ('array', 'pmatrix', 'bmatrix', 'smallmatrix'):
        #    self.assertEqualUpToWhitespace(
        #        LatexNodes2Text().latex_to_text(
        #            r"\begin{%(env)s}stuff stuff\end{%(env)s}"%{'env':env}
        #        ),
        #        "< " + " ".join(env) + " >" # substituted by placeholder (for now)
        #    )

        self.assertEqualUpToWhitespace(
            LatexNodes2Text().latex_to_text(
                r"\includegraphics[width=3in]{fig/some_graphics.png}"
            ),
            "< g r a p h i c s >"
        )

    def test_repl_eqn(self):

        for env in ('equation', 'equation*', 'eqnarray', 'eqnarray*',
                    'align', 'align*', 'multline', 'multline*',
                    'gather', 'gather*', 'dmath', 'dmath*'):

            self.assertEqualUpToWhitespace(
                LatexNodes2Text(strict_latex_spaces='except-in-equations').latex_to_text(
                    r"\begin{%(env)s} e \approx 2.718 \end{%(env)s}"%{'env':env}
                ),
                u"e ≈ 2.718"
            )

    def test_repl_matrix_environment(self):

        for env, arg in (('array', '{lll}'), ('pmatrix', ''), ('bmatrix', ''),
                          ('smallmatrix', '')):
            self.assertEqualUpToWhitespace(
                LatexNodes2Text().latex_to_text(
                    r"\begin{%(env)s}%(arg)s1 &   2 & abcdef\\ 3 & 4\end{%(env)s}"
                    %{'env':env,'arg':arg}
                ),
                "[      1      2 abcdef;      3      4 ]"
            )

    def test_repl_matrix_environment_padding(self):

        def pmatrix(x):
            return LatexNodes2Text().latex_to_text(
                r"\begin{pmatrix}" + x + r"\end{pmatrix}"
            )

        self.assertEqual(
            pmatrix(r"1 &   2 & abcdef\\ 3 & 4"),
            "[      1      2 abcdef;      3      4 ]"
        )
        # cells up to 80 characters wide are aligned
        self.assertEqual(
            pmatrix(r"a & " + "x"*80 + r"\\ bb & c"),
            "[ " + " "*79 + "a " + "x"*80 + "; " + " "*78 + "bb " + " "*79 + "c ]"
        )
        # wider cells are not, the other ones are still aligned with each other
        self.assertEqual(
            pmatrix(r"a & " + "x"*81 + r"\\ bb & c"),
            "[  a " + "x"*81 + "; bb  c ]"
        )
        self.assertEqual(
            pmatrix("x"*81 + r"\\" + "y"*100),
            "[ " + "x"*81 + "; " + "y"*100 + " ]"
        )
        # no cell at all
        self.assertEqualUpToWhitespace(pmatrix(""), "[ ]")

    def test_repl_matrix_environment_nested_output_size(self):

        def nested(depth):
            return LatexNodes2Text().latex_to_text(
                "$" + r"\begin{pmatrix}a&b\\" * depth + "x"
                + r"\end{pmatrix}" * depth + "$"
            )

        self.assertEqual(nested(2), "[          a          b; [ a b; x ] ]")

        # the length must not be multiplied at each level; once the inner matrix
        # is wider than the limit, each level adds the same number of characters
        lengths = [ len(nested(depth)) for depth in (10, 11, 12) ]
        self.assertEqual(lengths[2] - lengths[1], lengths[1] - lengths[0])
        self.assertTrue(lengths[2] < 1000)

    def test_repl_doc_title(self):

        # test that \title/\author/\date work and produce something reasonable
        # (exact output might change in the future)

        self.assertEqualUpToWhitespace(
                LatexNodes2Text().latex_to_text(
                    r"""
\title{The Title}
\author{The Author(s)}
\date{July 4, 2020}
\maketitle
"""
                ),
            r"""
The Title
    The Author(s)
    July 4, 2020
=================
"""
        )
        # missing all \title, \author, \date
        today = '{dt:%B} {dt.day}, {dt.year}'.format(dt=datetime.datetime.now())
        eqhrule = '=' * max(4+len(r'[NO \author GIVEN]'), 4+len(today))
        self.assertEqualUpToWhitespace(
                LatexNodes2Text().latex_to_text(
                    r"""
\maketitle
"""
                ),
            r"""
[NO \title GIVEN]
    [NO \author GIVEN]
    %(today)s
%(eqhrule)s
""" % { 'today': today, 'eqhrule': eqhrule }
        )

    def test_repl_doc_title_with_maketitle_inside(self):

        doc_title = "T\n    A\n    D\n=====\n\n"

        for latex in (
                r"\title{T}\author{A}\date{D}\maketitle",
                # \maketitle in the argument is ignored
                r"\title{\maketitle T\maketitle}\author{A\maketitle}\date{\maketitle D}\maketitle",
                # also if another title was set before, or is set in the argument
                r"\title{x}\author{A}\date{D}\title{\maketitle T}\maketitle",
                r"\title{\title{x}\maketitle T}\author{A}\date{D}\maketitle",
                r"\title{T\author{\date{D}\maketitle A}\maketitle}\maketitle",
        ):
            self.assertEqual(LatexNodes2Text().latex_to_text(latex), doc_title)

        # the length must not be multiplied each time
        for macroname in ('title', 'author', 'date'):
            m = '\\' + macroname
            for latex in (
                    m + "{x}" + (m + r"{\maketitle\maketitle}") * 6 + r"\maketitle",
                    (m + "{") * 6 + "x" + r"}\maketitle" * 6,
            ):
                self.assertTrue(len(LatexNodes2Text().latex_to_text(latex)) < 1000)

    def test_repl_doc_title_after_exception(self):

        def fail(node, l2tobj):
            raise ValueError("some error")

        latex_context = get_default_latex_context_db()
        latex_context.add_context_category(
            'test-fail', macros=[ MacroTextSpec('fail', simplify_repl=fail) ], prepend=True
        )
        l2t = LatexNodes2Text(latex_context=latex_context)
        with self.assertRaises(ValueError):
            l2t.latex_to_text(r"\title{\fail}")
        # \maketitle has an effect again
        self.assertEqual(
            l2t.latex_to_text(r"\title{T}\author{A}\date{D}\maketitle"),
            "T\n    A\n    D\n=====\n\n"
        )


    @unittest.skipIf( sys.maxunicode < 0x10FFFF,
                      "no math alphabets on narrow python builds")
    def test_math_alphabets(self):

        def gen_latex(macroname):
            return r"""
%s{-ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz-}
""".strip() % ('\\'+macroname)

        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathbf') ),
            '-𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙 𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳-'
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathit') ),
            '-𝐴𝐵𝐶𝐷𝐸𝐹𝐺𝐻𝐼𝐽𝐾𝐿𝑀𝑁𝑂𝑃𝑄𝑅𝑆𝑇𝑈𝑉𝑊𝑋𝑌𝑍 𝑎𝑏𝑐𝑑𝑒𝑓𝑔ℎ𝑖𝑗𝑘𝑙𝑚𝑛𝑜𝑝𝑞𝑟𝑠𝑡𝑢𝑣𝑤𝑥𝑦𝑧-'
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathsf') ),
            '-𝖠𝖡𝖢𝖣𝖤𝖥𝖦𝖧𝖨𝖩𝖪𝖫𝖬𝖭𝖮𝖯𝖰𝖱𝖲𝖳𝖴𝖵𝖶𝖷𝖸𝖹 𝖺𝖻𝖼𝖽𝖾𝖿𝗀𝗁𝗂𝗃𝗄𝗅𝗆𝗇𝗈𝗉𝗊𝗋𝗌𝗍𝗎𝗏𝗐𝗑𝗒𝗓-'
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathbb') ),
            '-𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ 𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫-'
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathtt') ),
            '-𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉 𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣-'
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathcal') ),
            '-𝒜ℬ𝒞𝒟ℰℱ𝒢ℋℐ𝒥𝒦ℒℳ𝒩𝒪𝒫𝒬ℛ𝒮𝒯𝒰𝒱𝒲𝒳𝒴𝒵 𝒶𝒷𝒸𝒹ℯ𝒻ℊ𝒽𝒾𝒿𝓀𝓁𝓂𝓃ℴ𝓅𝓆𝓇𝓈𝓉𝓊𝓋𝓌𝓍𝓎𝓏-'
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathscr') ),
            '-𝒜ℬ𝒞𝒟ℰℱ𝒢ℋℐ𝒥𝒦ℒℳ𝒩𝒪𝒫𝒬ℛ𝒮𝒯𝒰𝒱𝒲𝒳𝒴𝒵 𝒶𝒷𝒸𝒹ℯ𝒻ℊ𝒽𝒾𝒿𝓀𝓁𝓂𝓃ℴ𝓅𝓆𝓇𝓈𝓉𝓊𝓋𝓌𝓍𝓎𝓏-'
        )
        self.assertEqual(
            LatexNodes2Text().latex_to_text( gen_latex('mathfrak') ),
            '-𝔄𝔅ℭ𝔇𝔈𝔉𝔊ℌℑ𝔍𝔎𝔏𝔐𝔑𝔒𝔓𝔔ℜ𝔖𝔗𝔘𝔙𝔚𝔛𝔜ℨ 𝔞𝔟𝔠𝔡𝔢𝔣𝔤𝔥𝔦𝔧𝔨𝔩𝔪𝔫𝔬𝔭𝔮𝔯𝔰𝔱𝔲𝔳𝔴𝔵𝔶𝔷-'
        )


    #
    # test utilities
    #

    def assertEqualUpToWhitespace(self, a, b):
        a2 = re.sub(r'\s+', ' ', a).strip()
        b2 = re.sub(r'\s+', ' ', b).strip()
        self.assertEqual(a2, b2)




if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    unittest.main()
#
