<div class="cover">
<div class="cover-hero">
<div class="cover-title">JabRef Maintainability Audit</div>
<div class="cover-authors">Miłosz Sobol, Adam Bednarek</div>
</div>
<p class="cover-purpose">This document's purpose is to assess the maintainability of JabRef by combining static code analysis, code smell detection and an analysis of the project's Git history, to identify the critical maintainability bottlenecks, explain their root causes and propose a prioritised refactoring plan.</p>
</div>

<!-- toc:begin -->
<div class="toc">
<div class="toc-title">Contents</div>
<a class="toc-1" href="#1-executive-summary"><span class="n">1</span><span class="t">Executive summary</span><span class="p">2</span></a>
<a class="toc-1" href="#2-methodology-and-setup"><span class="n">2</span><span class="t">Methodology and setup</span><span class="p">3</span></a>
<a class="toc-2" href="#21-scope"><span class="n">2.1</span><span class="t">Scope</span><span class="p">3</span></a>
<a class="toc-2" href="#22-toolchain-and-configuration"><span class="n">2.2</span><span class="t">Toolchain and configuration</span><span class="p">4</span></a>
<a class="toc-2" href="#23-data-rules"><span class="n">2.3</span><span class="t">Data rules</span><span class="p">4</span></a>
<a class="toc-2" href="#24-limitations"><span class="n">2.4</span><span class="t">Limitations</span><span class="p">4</span></a>
<a class="toc-1" href="#3-results-of-the-analysis"><span class="n">3</span><span class="t">Results of the analysis</span><span class="p">6</span></a>
<a class="toc-2" href="#31-static-metrics-and-code-smells-tasks-11-12"><span class="n">3.1</span><span class="t">Static metrics and code smells (Tasks 1.1, 1.2)</span><span class="p">6</span></a>
<a class="toc-2" href="#32-hotspots-complexity-and-change-frequency-task-21"><span class="n">3.2</span><span class="t">Hotspots: complexity and change frequency (Task 2.1)</span><span class="p">7</span></a>
<a class="toc-2" href="#33-logical-coupling-task-22"><span class="n">3.3</span><span class="t">Logical coupling (Task 2.2)</span><span class="p">8</span></a>
<a class="toc-2" href="#34-knowledge-loss-task-23"><span class="n">3.4</span><span class="t">Knowledge loss (Task 2.3)</span><span class="p">9</span></a>
<a class="toc-2" href="#35-test-coverage-task-33-input"><span class="n">3.5</span><span class="t">Test coverage (Task 3.3 input)</span><span class="p">10</span></a>
<a class="toc-2" href="#36-from-signals-to-issues-selection-for-stage-3"><span class="n">3.6</span><span class="t">From signals to issues (selection for Stage 3)</span><span class="p">10</span></a>
<a class="toc-1" href="#4-diagnostic-cards"><span class="n">4</span><span class="t">Diagnostic cards</span><span class="p">11</span></a>
<a class="toc-2" href="#41-issue-1-preferences-subsystem-cost-of-change"><span class="n">4.1</span><span class="t">Issue #1: Preferences subsystem (cost of change)</span><span class="p">11</span></a>
<a class="toc-2" href="#42-issue-2-git-integration-hidden-coupling"><span class="n">4.2</span><span class="t">Issue #2: Git integration (hidden coupling)</span><span class="p">13</span></a>
<a class="toc-2" href="#43-issue-3-orphaned-features-knowledge-loss"><span class="n">4.3</span><span class="t">Issue #3: Orphaned features (knowledge loss)</span><span class="p">15</span></a>
<a class="toc-2" href="#44-other-findings"><span class="n">4.4</span><span class="t">Other findings</span><span class="p">16</span></a>
<a class="toc-1" href="#5-prioritised-roadmap"><span class="n">5</span><span class="t">Prioritised roadmap</span><span class="p">18</span></a>
<a class="toc-2" href="#51-method"><span class="n">5.1</span><span class="t">Method</span><span class="p">18</span></a>
<a class="toc-2" href="#52-result"><span class="n">5.2</span><span class="t">Result</span><span class="p">18</span></a>
<a class="toc-2" href="#53-roadmap-in-waves"><span class="n">5.3</span><span class="t">Roadmap in waves</span><span class="p">19</span></a>
<a class="toc-1" href="#appendix-a-artifacts-and-reproduction"><span class="n">A</span><span class="t">Artifacts and reproduction</span><span class="p">21</span></a>
</div>
<!-- toc:end -->

