use Cwd;
my $root = getcwd();

@default_files = ('main.tex');
$out_dir = 'out';
$pdf_mode = 1;
$pdflatex = 'pdflatex -synctex=1 -interaction=nonstopmode -file-line-error %O %S';
# One run for every .idx file (index, acronyms), all with the same style.
$makeindex = 'makeindex -s notes-index.ist %O -o %D %S';

$ENV{TEXINPUTS} = join(':', '.', "$root/", "$root/styles//", "$root/config//", "$root/chapters//", $ENV{TEXINPUTS} // '');
$ENV{BIBINPUTS} = join(':', '.', "$root/bibliography//", $ENV{BIBINPUTS} // '');
$ENV{INDEXSTYLE} = join(':', '.', "$root/styles//", $ENV{INDEXSTYLE} // '');
$ENV{max_print_line} = 10000;
