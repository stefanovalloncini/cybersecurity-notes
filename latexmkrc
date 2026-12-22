use Cwd;
my $root = getcwd();

@default_files = ('main.tex');
$out_dir = 'out';
$pdf_mode = 1;
$pdflatex = 'pdflatex -synctex=1 -interaction=nonstopmode -file-line-error %O %P';
# NOTES_LANG selects the language of the fixed labels (styles/lang); empty means English.
$pre_tex_code = $ENV{NOTES_LANG} ? "\\def\\noteslang{$ENV{NOTES_LANG}}" : '';

# NOTES_TREE, an absolute path, is the folder of the generated sources of a translation: they are
# found before the English ones.
my @tree = $ENV{NOTES_TREE} ? ("$ENV{NOTES_TREE}/", "$ENV{NOTES_TREE}/chapters//") : ();

# One run for every .idx file (index, acronyms), all with the same style, through a filter.
# A plain \index{X} on the page where X is defined (\term, \acro: page format idxmain) makes
# makeindex warn "Conflicting entries: multiple encaps for the same page" and print the page
# twice. Pages move whenever the notes change, so such plain entries are dropped here: the page
# is printed once, in bold. The .idx written by LaTeX is not touched (latexmk watches it);
# makeindex reads the filtered lines from a pipe and writes the .ind and .ilg that latexmk and
# `make check' expect. %O passes on latexmk's options for makeindex (-q with -silent).
# A translation (NOTES_LANG) is sorted by upmendex instead: makeindex misplaces accented letters.
$makeindex = 'internal notes_makeindex %O %S %D';
sub notes_makeindex {
    my ($ind, $idx) = (pop, pop);
    (my $ilg = $ind) =~ s/\.ind$/.ilg/;
    open(my $in, '<', $idx) or return 1;
    my @lines = <$in>;
    close $in;
    # A line is \indexentry{key|format}{page}; hyperref writes the format hyperpage for a plain
    # entry, hyperxindexformat{\idxmain} (older versions: hyperindexformat) for a defining one.
    my %main = map { /^\\indexentry\{(.*)\|(?:hyperx?indexformat\{\\idxmain\}|idxmain)\}\{([^{}]*)\}$/
                     ? ("$1\0$2" => 1) : () } @lines;
    # A dropped line is left empty, so that the line numbers in the .ilg are those of the .idx.
    my @kept = map { /^\\indexentry\{(.*?)(?:\|hyperpage)?\}\{([^{}]*)\}$/ && $main{"$1\0$2"} ? "\n" : $_ }
                   @lines;
    # A chapter may have no entry for a list. makeindex then writes an empty .ind; upmendex fails.
    if ($ENV{NOTES_LANG} && !grep(/\S/, @kept)) {
        for my $file ($ind, $ilg) {
            open(my $empty, '>', $file) or return 1;
            close $empty;
        }
        return 0;
    }
    my @program = $ENV{NOTES_LANG} ? ('upmendex', '-s', 'notes-upmendex.ist') : ('makeindex');
    open(my $mi, '|-', @program, '-s', 'notes-index.ist', @_, '-o', $ind, '-t', $ilg) or return 1;
    print $mi @kept;
    close $mi;
    return $?;
}

$ENV{TEXINPUTS} = join(':', @tree, '.', "$root/", "$root/styles//", "$root/config//", "$root/chapters//", $ENV{TEXINPUTS} // '');
$ENV{BIBINPUTS} = join(':', '.', "$root/bibliography//", $ENV{BIBINPUTS} // '');
$ENV{INDEXSTYLE} = join(':', '.', "$root/styles//", $ENV{INDEXSTYLE} // '');
$ENV{max_print_line} = 10000;
