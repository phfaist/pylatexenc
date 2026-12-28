============
Changes
============


pylatexenc 2.12
===============

This release fixes security issues.  You should upgrade if you process LaTeX code
or input files that come from other people.

- `latex2text`: With `strict_input=True` in
  :py:meth:`~pylatexenc.latex2text.LatexNodes2Text.set_tex_input_directory()`,
  the macros ``\input`` and ``\include`` could still read files outside of the
  given directory:

  + through a symbolic link ``link.tex``, if the macro was called without the
    file extension as ``\input{link}``;

  + through any symbolic link, if the directory also contained a symbolic link
    that points to itself (depending on the python version);

  + without any symbolic link, in a neighboring directory whose name starts with
    the name of the given directory, as in ``\input{../dir-other/file}`` for the
    directory ``dir``.

  The extensions ``.tex`` and ``.latex`` are now added to the file name exactly as
  it is given.  For instance, ``\input{name/}`` no longer finds ``name.tex``.

- `latex2text`: A very short input could exhaust the memory, because each level or
  repetition of certain constructs multiplied the length of the output:

  + Nested accent macros, as in ``\'{\'{\'{x}}}``.  A character that already has
    accents now gets a further accent only once.

  + Nested matrix environments.  Cells that are wider than 80 characters are no
    longer taken into account for aligning the columns.

  + ``\maketitle`` inside of the argument of ``\title``, ``\author``, or
    ``\date``.  It is now ignored there.

- `latexwalker`: The time to parse nested macros or environments with unclosed
  arguments, as in ``\frac{\frac{\frac{``, no longer doubles with each level.

- `latex2text`: A matrix environment without any cells no longer raises an error.

pylatexenc 2.11
===============

- `latexencode`: added character definitions for U+01E7 (latin small letter g
  with caron, :pr:`65`) and for the superscript and subscript characters
  U+2070 to U+209C.

- `latex2text`: ``\ensuremath{...}`` is now replaced by its contents.

pylatexenc 2.10
===============

- Added :py:class:`pylatexenc.latexencode.PartialLatexToLatexEncoder` which can
  help to avoid double-escaping some existing LaTeX expressions in the string
  that we want to LaTeX-encode.

- The :py:class:`pylatexenc.latexencode.UnicodeToTextConversionRule` now has a
  :py:attr:`~pylatexenc.latexencode.UnicodeToTextConversionRule.replacement_text_protection`
  field which can be used to override the default `replacement_text_protection`
  set on a :py:class:`pylatexenc.latexencode.UnicodeToTextEncoder` object.  Also
  the `replacement_text_protection` fields accept an arbitrary callable object.

- added some known macro definitions for :py:mod:`~pylatexenc.latexwalker` and
  :py:mod:`~pylatexenc.latex2text`, such as ``\definecolor`` and ``\textcolor``.

- Bug fixes (including :issue:`57`)

pylatexenc 2.9
==============

- Bug fixes (including issues :issue:`49`, :issue:`51`, :pr:`52`, :pr:`53`,
  :pr:`54`)

pylatexenc 2.8
==============

- `latex2text` module: Basic support for array and matrix environments.
  Matrices are represented inline, in the form ``[ a b; c d ]``.

- `latexencode` bugfix (issue :issue:`44`)

pylatexenc 2.7
==============

- Bug fix: the parser now disambiguates ``$$`` as either a display math
  delimiter or two inline math delimiters as in ``$a$$b$`` (issue :issue:`43`)

pylatexenc 2.6
==============

- In `latex2text`:

  + Bug fix: default behavior of the `strict_latex_spaces` option in the
    :py:class:`pylatexenc.latex2text.LatexNodes2Text()` constructor

  + fix ``\le``, ``\ge``, ``\leqslant``, ``\geqslant`` (issue :issue:`41`)

  + reorganized the default latex symbol categories


pylatexenc 2.5
==============

- `latex2text`: Add support for ``\mathbb{}``, ``\mathbf{}`` and some friends
  (issue :issue:`40`)

pylatexenc 2.4
==============

- Bug fixes in how `latex2text` attempts to recover from parse errors in
  tolerant mode

pylatexenc 2.3
==============

- Minor bug fixes in `latex2text`


pylatexenc 2.2
==============

Version 2.2 brings a few minor bug fixes and improvements over version 2.1:

- `pylatexenc.latex2text` supports more LaTeX symbols

- `latex2text` and `latexwalker` command-line utilities accept a new `-c` option
  where you can directly specify LaTeX code

- minor bug fixes


pylatexenc 2.1
==============

Version 2.1 brings a few minor bug fixes to version 2.0.


pylatexenc 2.0
==============

.. toctree::
   :maxdepth: 1

   new-in-pylatexenc-2

- see in particular the :ref:`list of changes that might affect existing code
  <new-in-pylatexenc-2-api-changes>` if you're using some advanced features of
  `pylatexenc`.


pylatexenc 1.x
==============

See description of updates and changes on the `github releases page
<https://github.com/phfaist/pylatexenc/releases>`_.
