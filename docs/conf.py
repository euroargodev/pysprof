import datetime
# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'pysprof'
copyright = "2026-%s, Pysprof Developers" % datetime.datetime.now().year
author = "Pysprof Developers"
release = '0.1.0'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ['sphinx.ext.autodoc', 'numpydoc', 'sphinx.ext.extlinks']

# numpydoc: do not list methods a second time in a summary table (autodoc :members: does it)
numpydoc_show_class_members = False

# Links to the MATLAB code of matsprof, at a fixed commit:
# :mono:`L249-L253` -> create_mono_cycle_synthetic_profile.m#L249-L253
matsprof_commit = '9c39233022c7c74ce981ff4fec4eeed6020e54d2'
_matsprof_src = f'https://github.com/euroargodev/matsprof/blob/{matsprof_commit}/src/'
extlinks = {
    'mono': (_matsprof_src + 'create_mono_cycle_synthetic_profile.m#%s', 'mono %s'),
    'multi': (_matsprof_src + 'create_multi_cycle_synthetic_profile.m#%s', 'multi %s'),
}

exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']



# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'sphinx_book_theme'
html_theme_options = {
    "repository_url": "https://github.com/euroargodev/pysprof",
    "use_repository_button": True,
}