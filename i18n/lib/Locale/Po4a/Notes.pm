# po4a format of the notes: LaTeX, with the code blocks copied as they are and never offered for
# translation. Used as `[type: notes]`, with
# PERL5OPT=-Ii18n/lib (the Homebrew wrapper of po4a overwrites PERL5LIB).
package Locale::Po4a::Notes;

use 5.16.0;
use strict;
use warnings;

use Locale::Po4a::LaTeX;
use parent -norequire, qw(Locale::Po4a::LaTeX);

# Inside these environments every paragraph goes to the output untouched. po4a calls the hook
# with each paragraph of the block; the one that closes the block is handed back to the normal
# code, with the hook switched off for the \end{...} line only, so that the environment is left.
for my $env (qw(minted)) {
    Locale::Po4a::TeX::register_verbatim_environment($env);
    $Locale::Po4a::TeX::translate_buffer_env{$env} = sub {
        my ( $self, $buffer, $no_wrap, @env ) = @_;
        if ( $buffer =~ m/^(.*?)(\n?\\end\{\Q$env\E\})(.*)$/s ) {
            my ( $code, $end, $rest ) = ( $1, $2, $3 );
            my ( $t1, $t2 ) = ( "", "" );
            {
                local $Locale::Po4a::TeX::translate_buffer_env{$env};
                ( $t1, @env ) = Locale::Po4a::TeX::translate_buffer( $self, $end, $no_wrap, @env );
            }
            ( $t2, @env ) = Locale::Po4a::TeX::translate_buffer( $self, $rest, $no_wrap, @env );
            return ( $code . $t1 . $t2, @env );
        }
        return ( $buffer, @env );
    };
}

# One PO file for each source file: an \input line stays as it is, and the file it names is not
# read here (it is a source file of its own).
sub read {
    my $self = shift;
    return $self->Locale::Po4a::TransTractor::read(@_);
}

1;
