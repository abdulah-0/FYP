%% ============================================================================
%%  cuifyp.cls  --  Final Year Project (FYP) Report Class
%%  Faculty of Engineering, COMSATS University Islamabad (CUI)
%%  Implements the report format of the FYP Evaluation Framework (Version 2).
%%
%%  Options:   (default)  guidance boxes are SHOWN (for students while drafting)
%%             final      guidance boxes are HIDDEN (use for the submitted copy)
%% ============================================================================
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{cuifyp}[2026/11/26 v1.0 CUI FoE Final Year Project Report]

\newif\ifcui@guidance \cui@guidancetrue
\DeclareOption{final}{\cui@guidancefalse}
\DeclareOption{guidance}{\cui@guidancetrue}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{report}}
\ProcessOptions\relax
\LoadClass[12pt,a4paper]{report}

%% ---------------------------------------------------------------- Fonts ----
% Framework: body text 12 pt Times New Roman, justified.
% (mathptmx = Times-compatible font that is available on every TeX system,
%  including Overleaf; text and maths both match Times New Roman.)
\RequirePackage[T1]{fontenc}
\RequirePackage[utf8]{inputenc}
\RequirePackage{mathptmx}
\RequirePackage{microtype}

%% -------------------------------------------------------------- Layout ----
\RequirePackage[a4paper,left=3.5cm,right=2.5cm,top=2.5cm,bottom=2.5cm,
                headheight=15pt,footskip=1.2cm]{geometry}
\RequirePackage{setspace}
\onehalfspacing
\setlength{\parindent}{1.2em}
\setlength{\parskip}{0pt}
\setlength{\emergencystretch}{3em}
\RequirePackage{etoolbox}

%% ------------------------------------------------------------ Packages ----
\RequirePackage{amsmath,amssymb}
\RequirePackage{graphicx,xcolor}
\RequirePackage{booktabs,array,tabularx,multirow,longtable}
\RequirePackage[shortlabels]{enumitem}
\setlist{itemsep=2pt,topsep=4pt,parsep=0pt}
\RequirePackage{caption,subcaption}
\RequirePackage{tikz}
\usetikzlibrary{positioning,arrows.meta,shapes.geometric,fit,calc}
\RequirePackage{listings}
\RequirePackage{pgfgantt}
\RequirePackage{siunitx}
\RequirePackage[nohyperlinks]{acronym}
\RequirePackage{fancyhdr}
\RequirePackage{titlesec}
\RequirePackage{tocloft}
\RequirePackage[most]{tcolorbox}

\numberwithin{equation}{chapter}
\setcounter{secnumdepth}{3}
\setcounter{tocdepth}{3}
\renewcommand{\arraystretch}{1.15}

\captionsetup{font=small,labelfont=bf,justification=justified,singlelinecheck=true}
\captionsetup[table]{position=top,skip=6pt}
\captionsetup[figure]{position=bottom,skip=6pt}
\AtBeginEnvironment{table}{\small}
\AtBeginEnvironment{longtable}{\small}

\lstset{basicstyle=\ttfamily\footnotesize,numbers=left,numberstyle=\tiny\color{gray},
  keywordstyle=\color{blue!60!black}\bfseries,commentstyle=\color{green!40!black}\itshape,
  stringstyle=\color{red!60!black},breaklines=true,frame=single,captionpos=b,
  tabsize=2,showstringspaces=false,xleftmargin=1.6em,aboveskip=8pt,belowskip=4pt}

\RequirePackage[hidelinks,bookmarksnumbered,unicode]{hyperref}

%% ------------------------------------------------- Headings (titlesec) -----
\titleformat{\chapter}[display]
  {\normalfont\bfseries\raggedright}
  {\fontsize{14}{16}\selectfont\@chapapp\ \thechapter}
  {6pt}
  {\titlerule\vspace{10pt}\fontsize{22}{26}\selectfont}
\titleformat{name=\chapter,numberless}[block]
  {\normalfont\bfseries\centering}{}{0pt}{\fontsize{22}{26}\selectfont}
\titlespacing*{\chapter}{0pt}{0pt}{28pt}
\titleformat{\section}{\normalfont\fontsize{14}{17}\bfseries}{\thesection}{1em}{}
\titleformat{\subsection}{\normalfont\fontsize{12}{15}\bfseries}{\thesubsection}{1em}{}
\titleformat{\subsubsection}{\normalfont\fontsize{12}{15}\bfseries\itshape}{\thesubsubsection}{1em}{}
\titlespacing*{\section}{0pt}{18pt}{8pt}
\titlespacing*{\subsection}{0pt}{14pt}{6pt}
\titlespacing*{\subsubsection}{0pt}{10pt}{4pt}

%% --------------------------------------------- Header / footer (fancyhdr) --
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\chaptermark}[1]{\markboth{\@chapapp\ \thechapter: #1}{}}
\fancyhead[L]{\small\itshape\leftmark}
\fancyhead[R]{\small\cui@shorttitle}
\fancyfoot[C]{\small\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\small\thepage}\renewcommand{\headrulewidth}{0pt}}

%% ----------------------------------------------------- Table of contents ---
\renewcommand{\cftchapfont}{\bfseries}
\renewcommand{\cftchappagefont}{\bfseries}
\renewcommand{\cftchapleader}{\bfseries\cftdotfill{\cftdotsep}}
\setlength{\cftbeforechapskip}{8pt}
\setlength{\cftbeforesecskip}{2pt}
\setlength{\cftbeforesubsecskip}{1pt}
\setlength{\cftbeforesubsubsecskip}{1pt}
\setlength{\cftchapindent}{0em}\setlength{\cftchapnumwidth}{2.2em}
\setlength{\cftsecindent}{2.2em}\setlength{\cftsecnumwidth}{2.6em}
\setlength{\cftsubsecindent}{4.8em}\setlength{\cftsubsecnumwidth}{3.4em}
\setlength{\cftsubsubsecindent}{8.2em}\setlength{\cftsubsubsecnumwidth}{4em}
\setlength{\cftfigindent}{0em}\setlength{\cftfignumwidth}{2.8em}
\setlength{\cfttabindent}{0em}\setlength{\cfttabnumwidth}{2.8em}

\renewcommand{\contentsname}{Table of Contents}
\renewcommand{\cfttoctitlefont}{\hfill\bfseries\fontsize{22}{26}\selectfont}
\renewcommand{\cftaftertoctitle}{\hfill}
\renewcommand{\cftloftitlefont}{\hfill\bfseries\fontsize{22}{26}\selectfont}
\renewcommand{\cftafterloftitle}{\hfill}
\renewcommand{\cftlottitlefont}{\hfill\bfseries\fontsize{22}{26}\selectfont}
\renewcommand{\cftafterlottitle}{\hfill}
\setlength{\cftbeforetoctitleskip}{0pt}\setlength{\cftaftertoctitleskip}{24pt}
\setlength{\cftbeforeloftitleskip}{0pt}\setlength{\cftafterloftitleskip}{24pt}
\setlength{\cftbeforelottitleskip}{0pt}\setlength{\cftafterlottitleskip}{24pt}
\newcommand{\cuitableofcontents}{\clearpage\begingroup\singlespacing\tableofcontents\endgroup}
\newcommand{\cuilistoffigures}{\clearpage\phantomsection
  \addcontentsline{toc}{chapter}{\listfigurename}\begingroup\singlespacing\listoffigures\endgroup}
\newcommand{\cuilistoftables}{\clearpage\phantomsection
  \addcontentsline{toc}{chapter}{\listtablename}\begingroup\singlespacing\listoftables\endgroup}

%% -------------------------------------------------- Matter / appendices ----
\newcommand{\frontmatter}{\clearpage\pagenumbering{roman}}
\newcommand{\mainmatter}{\clearpage\pagenumbering{arabic}}
\newcommand{\backmatter}{\clearpage}
\let\cui@oldappendix\appendix
\renewcommand{\appendix}{\cui@oldappendix
  \addtocontents{toc}{\protect\renewcommand{\protect\cftchappresnum}{Appendix~}%
    \protect\setlength{\protect\cftchapnumwidth}{6.6em}}}
% Unnumbered chapter that is listed in the Table of Contents
\newcommand{\frontchapter}[1]{\clearpage\phantomsection\chapter*{#1}%
  \addcontentsline{toc}{chapter}{#1}\markboth{#1}{}}
% Unnumbered chapter that is NOT listed in the Table of Contents
\newcommand{\plainchapter}[1]{\clearpage\chapter*{#1}\markboth{#1}{}}
\newcommand{\cuibibliography}[1]{\clearpage\phantomsection
  \addcontentsline{toc}{chapter}{Bibliography}%
  \bibliographystyle{IEEEtran}\bibliography{#1}}

%% ---------------------------------------------------- Metadata commands ----
\def\cui@title{Write Project Title}
\def\cui@shorttitle{}
\def\cui@dept{Computer Engineering}
\def\cui@degree{Bachelor of Science in Computer Engineering}
\def\cui@campus{Islamabad}
\def\cui@date{Month Year}
\def\cui@logo{figures/cui_logo.jpg}
\def\cui@students{}
\def\cui@sup{Name}\def\cui@supd{Designation}
\def\cui@cosup{}\def\cui@cosupd{}
\def\cui@ieA{Name}\def\cui@ieAd{Designation}
\def\cui@ieB{Name}\def\cui@ieBd{Designation}
\def\cui@ee{Name}\def\cui@eed{Designation}
\def\cui@hod{Name}\def\cui@hodd{Designation}
\newcommand{\projecttitle}[1]{\def\cui@title{#1}\hypersetup{pdftitle={#1}}}
\newcommand{\shorttitle}[1]{\def\cui@shorttitle{#1}}
\newcommand{\department}[1]{\def\cui@dept{#1}}
\newcommand{\degree}[1]{\def\cui@degree{#1}}
\newcommand{\campus}[1]{\def\cui@campus{#1}}
\newcommand{\monthyear}[1]{\def\cui@date{#1}}
\newcommand{\logo}[1]{\def\cui@logo{#1}}
\newcommand{\addstudent}[2]{\g@addto@macro\cui@students{\cui@studentitem{#1}{#2}}}
\newcommand{\supervisor}[2]{\def\cui@sup{#1}\def\cui@supd{#2}}
\newcommand{\cosupervisor}[2]{\def\cui@cosup{#1}\def\cui@cosupd{#2}}
\newcommand{\internalexaminerone}[2]{\def\cui@ieA{#1}\def\cui@ieAd{#2}}
\newcommand{\internalexaminertwo}[2]{\def\cui@ieB{#1}\def\cui@ieBd{#2}}
\newcommand{\externalexaminer}[2]{\def\cui@ee{#1}\def\cui@eed{#2}}
\newcommand{\headofdepartment}[2]{\def\cui@hod{#1}\def\cui@hodd{#2}}
\newcommand{\cui@univ}{\MakeUppercase{COMSATS University \cui@campus}}

%% ------------------------------------------------------ Front pages --------
% 1. Cover / title page
\newcommand{\maketitlepage}{%
  \clearpage\thispagestyle{empty}%
  \begingroup\singlespacing
  \def\cui@studentitem##1##2{{\large\bfseries ##1\par}{\small ##2\par}\vspace{8pt}}%
  \begin{center}
    \vspace*{0.3cm}
    {\fontsize{22}{28}\bfseries\selectfont \cui@title\par}
    \vspace{1.0cm}
    \includegraphics[width=4.2cm]{\cui@logo}\par
    \vspace{1.0cm}
    {\Large\bfseries Final Year Project Report\par}
    \vspace{0.5cm}
    {\large\bfseries Presented\par}\vspace{0.2cm}
    {\large\bfseries by\par}\vspace{0.5cm}
    \cui@students
    \vspace{0.3cm}
    {\large\bfseries In Partial Fulfillment\par}\vspace{0.2cm}
    {\large of the Requirement for the Degree of\par}\vspace{0.2cm}
    {\large \cui@degree\par}\vspace{0.4cm}
    {\large\bfseries DEPARTMENT OF \MakeUppercase{\cui@dept}\par}
    \vfill
    {\fontsize{18}{22}\selectfont \cui@univ\par}\vspace{0.2cm}
    {\large \cui@date\par}
  \end{center}
  \endgroup\clearpage}

% 2. Declaration (wording as prescribed by the Framework)
\newcommand{\makedeclaration}{%
  \clearpage\thispagestyle{empty}\plainchapter{Declaration}\thispagestyle{empty}%
  \begingroup\onehalfspacing
  We, hereby declare that this project neither as a whole nor as a part there of has
  been copied out from any source. It is further declared that we have developed this
  project and the accompanied report entirely on the basis of our personal efforts made
  under the sincere guidance of our supervisor. No portion of the work presented in
  this report has been submitted in the support of any other degree or qualification of
  this or any other University or Institute of learning, if found we shall stand
  responsible.\par
  \endgroup
  \vspace{1.2cm}
  \begingroup
  \def\cui@studentitem##1##2{\noindent\textbf{Signature:} \underline{\hspace{5.5cm}}\par
     \vspace{2pt}\noindent\textbf{Name:} ##1\ (##2)\par\vspace{1.1cm}}%
  \cui@students
  \endgroup
  \vfill
  \begin{center}\textbf{\cui@univ}\\ \cui@date\end{center}
  \clearpage}

% 3. Inner title page
\newcommand{\makeinnertitle}{%
  \clearpage\thispagestyle{empty}%
  \begingroup\singlespacing
  \begin{center}
    \vspace*{0.5cm}
    {\fontsize{22}{28}\bfseries\selectfont \cui@title\par}\vspace{1.2cm}
    {\large An Undergraduate Final Year Project Report submitted to the\par}
    {\large Department of\par}\vspace{0.2cm}
    {\large\bfseries \MakeUppercase{\cui@dept}\par}\vspace{0.4cm}
    {\large As a Partial Fulfillment for the award of Degree\par}\vspace{0.2cm}
    {\large\bfseries \cui@degree\par}\vspace{0.6cm}
    {\large by\par}\vspace{0.3cm}
    \begingroup
    \def\cui@studentitem##1##2{##1 & ##2\\}%
    \begin{tabular}{@{}ll@{\hspace{2cm}}}
      \textbf{Name} & \textbf{Registration Number}\\[2pt]\hline\\[-8pt]
      \cui@students
    \end{tabular}
    \endgroup\par\vspace{1cm}
    {\large Supervised by\par}\vspace{0.3cm}
    {\large\bfseries \cui@sup\par}
    {\large \cui@supd,\par Department of \cui@dept\par CU \cui@campus\par}
    \ifx\cui@cosup\@empty\else
      \vspace{0.3cm}{\large Co-Supervised by\par}{\large\bfseries \cui@cosup\par}
      {\large \cui@cosupd\par}\fi
    \vfill
    {\fontsize{18}{22}\selectfont \cui@univ\par}\vspace{0.2cm}
    {\large \cui@date\par}
  \end{center}
  \endgroup\clearpage}

% 4. Final approval page
\newcommand{\cui@sigblock}[3]{\begin{minipage}[t]{#1}\centering\vspace{1.5cm}%
  \rule{0.92\linewidth}{0.4pt}\\[2pt]\textbf{#2}\\ #3\end{minipage}}
\newcommand{\makeapproval}{%
  \clearpage\thispagestyle{empty}\plainchapter{Final Approval}\thispagestyle{empty}%
  \begingroup\singlespacing
  \begin{center}
    This Project Titled\\[4pt] {\large\bfseries \cui@title}\\[4pt]
    Submitted for the Degree of\\[2pt] \textbf{\cui@degree}\\[4pt] by\\[6pt]
    \begingroup
    \def\cui@studentitem##1##2{##1 & ##2\\}%
    \begin{tabular}{@{}ll@{\hspace{2cm}}}
      \textbf{Name} & \textbf{Registration Number}\\[2pt]\hline\\[-8pt]
      \cui@students
    \end{tabular}
    \endgroup\\[10pt]
    has been approved for\\[2pt] \textbf{\cui@univ}
  \end{center}
  \vspace{0.6cm}
  \noindent\cui@sigblock{0.48\textwidth}{Supervisor}{\cui@sup\\ \cui@supd}\hfill
  \cui@sigblock{0.48\textwidth}{Head}{\cui@hod\\ \cui@hodd\\ Department of \cui@dept}\par
  \noindent\cui@sigblock{0.48\textwidth}{Internal Examiner-1}{\cui@ieA\\ \cui@ieAd}\hfill
  \cui@sigblock{0.48\textwidth}{Internal Examiner-2}{\cui@ieB\\ \cui@ieBd}\par
  \noindent\cui@sigblock{0.48\textwidth}{External Examiner}{\cui@ee\\ \cui@eed}\hfill
  \hspace{0.48\textwidth}
  \endgroup
  \clearpage}

%% ------------------------------------------------- Helpers for students ----
% Highlighted placeholder text
\newcommand{\ph}[1]{\textit{[#1]}}
% Check boxes for the SDG checklist
\newcommand{\cbon}{$\boxtimes$}
\newcommand{\cboff}{$\square$}
% Guidance boxes: shown by default, hidden with the `final` class option.
\newtcolorbox{cui@gbox}{enhanced,breakable,colback=yellow!10,colframe=orange!75!black,
  boxrule=0.5pt,arc=2pt,fonttitle=\bfseries\small,fontupper=\small\singlespacing,
  title={Guidance (delete before submission, or compile with the \texttt{final} option)},
  before skip=8pt,after skip=10pt}
\newenvironment{guidance}
  {\ifcui@guidance\begin{cui@gbox}\else\setbox\z@\vbox\bgroup\fi}
  {\ifcui@guidance\end{cui@gbox}\else\egroup\fi}
\endinput
