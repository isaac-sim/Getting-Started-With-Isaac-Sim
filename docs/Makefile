# SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Minimal makefile for Sphinx documentation
#

# You can set these variables from the command line, and also
# from the environment for the first two.
SPHINXOPTS    ?=
SPHINXBUILD   ?= sphinx-build
SOURCEDIR     = .
BUILDDIR      = _build

# Put it first so that "make" without argument is like "make help".
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help Makefile

# Catch-all target: route all unknown targets to Sphinx using the new
# "make mode" option.  $(O) is meant as a shortcut for $(SPHINXOPTS).
%: Makefile
	@$(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

# ---- make check: clean build + warning baseline + rendered-page audit ----
# Builds into its own directory from scratch (incremental builds hide warnings),
# fails on any warning not in _tools/warnings-baseline.txt, then audits the HTML.
CHECKDIR      = _build/check
CHECKWARN     = $(CHECKDIR)/warnings.txt
BASELINE      = _tools/warnings-baseline.txt
PYTHON       ?= python

.PHONY: check check-baseline

define check_build
	@rm -rf $(CHECKDIR) && mkdir -p $(CHECKDIR)
	@$(SPHINXBUILD) -b html -d $(CHECKDIR)/doctrees -w $(CHECKWARN) --no-color -q \
		"$(SOURCEDIR)" $(CHECKDIR)/html $(SPHINXOPTS) $(O) > $(CHECKDIR)/build.log 2>&1 \
		|| { tail -30 $(CHECKDIR)/build.log; echo "check: sphinx build FAILED"; exit 1; }
	@touch $(CHECKWARN)
endef

check:
	$(check_build)
	@rc=0; \
	$(PYTHON) _tools/check_warnings.py compare $(CHECKWARN) $(BASELINE) || rc=1; \
	$(PYTHON) _tools/audit_html.py $(CHECKDIR)/html || rc=1; \
	if [ $$rc -eq 0 ]; then echo "make check: OK"; else echo "make check: FAILED"; fi; \
	exit $$rc

check-baseline:
	$(check_build)
	@$(PYTHON) _tools/check_warnings.py write $(CHECKWARN) $(BASELINE)
