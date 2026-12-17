#############################################################################################################################################
#############################################################################################################################################
#############################################################################################################################################
#####																																	#####
#####                               █████   ███ ███  ██████   ███████  █████  ███████  █████    ███████									#####   ✨ ✨ ✨ ✨ ✨ ✨ NOTE ✨ ✨ ✨ ✨ ✨ ✨    
#####                              █     █   █   █    █    █  █  █  █    █    █  █  █    █       █    █									#####                                             
#####                              █         █   █    █    █     █       █       █       █       █										#####                                             
#####                              █         █   █    █    █     █       █       █       █       █  █									#####   This was written as a companion piece     
#####                               █████    █   █    █████      █       █       █       █       ████									#####   to lyric-postprocessor.pl                 
#####                                    █   █   █    █    █     █       █       █       █       █  █									#####                                             
#####                                    █   █   █    █    █     █       █       █       █       █										#####   As such, there are many corrections       
#####                              █     █   █   █    █    █     █       █       █       █   █   █    █									#####   made in lyric-postprocessor that are      
#####                               █████     ███    ██████     ███    █████    ███    ███████  ███████									#####   NOT made in subtitle-postprocessor        
#####  																																	#####                                             
#####  																																	#####   The intended workflow is to use BOTH,     
#####  																																	#####   so some of the use cases that are         
#####  																																	#####   properly processed by the workflow as     
#####    ██████     ███     █████   ███████        ██████   ██████     ███      ████   ███████   █████    █████     ███   ██████		#####   a whole may not be properly processed     
#####     █    █   █   █   █     █  █  █  █         █    █   █    █   █   █    █    █   █    █  █     █  █     █   █   █   █    █		#####   if you only use 1 piece or another        
#####     █    █  █     █  █           █            █    █   █    █  █     █  █         █       █        █        █     █  █    █		#####                                             
#####     █    █  █     █  █           █            █    █   █    █  █     █  █         █  █    █        █        █     █  █    █		#####   A valid way of coping with this is to     
#####     █████   █     █   █████      █            █████    █████   █     █  █         ████     █████    █████   █     █  █████		#####   duplicate the code in both scripts ——     
#####     █       █     █        █     █   ███████  █        █  █    █     █  █         █  █          █        █  █     █  █  █			#####   To some extent, this has been done.       
#####     █       █     █        █     █            █        █  ██   █     █  █         █             █        █  █     █  █  ██		#####                                             
#####     █        █   █   █     █     █            █        █   █    █   █    █    █   █    █  █     █  █     █   █   █   █   █		#####   But we are never claming 100％ on this.   
#####    ████       ███     █████     ███          ████     ███  ██    ███      ████   ███████   █████    █████     ███   ███  ██		##### 
#####																																	#####  
#############################################################################################################################################
#############################################################################################################################################
#############################################################################################################################################

#!/usr/bin/env perl                                                                                    # Specify the script interpreter
use strict;                                                                                            # Enforce strict variable declaration rules
use warnings;                                                                                          # Display warnings for potential errors
use Cwd qw(abs_path);
use Encode qw(decode encode FB_CROAK LEAVE_SRC);
use Fcntl qw(O_CREAT O_EXCL O_WRONLY);
use File::Find qw(find);
use POSIX qw(strftime);
use utf8;                                                                                              # enable UTF-8 character support
binmode(STDOUT, ":utf8");																			   # enable UTF-8 character support on standard out
binmode(STDIN , ":utf8");																			   # enable UTF-8 character support on standard in
binmode(STDERR, ":utf8");																			   # enable UTF-8 character support on standard err
use FindBin;
use lib $FindBin::Bin;
use DeCensor;
use LimitRepeats;
use WhisperAIProcessing;
use AbbreviatedWords;

################################################################################################################################################################################################################################################

################################## CONFIG: SUIBTITLE-SPECIFIC CONFIG: ################################## 

my $LEAVE_CENSORSHIP                    =  0;								 # Set to 0 to de-censor things, set to 1 to leave things censored
my $REMOVE_PERIODS                      =  1;                                # Remove a single trailing period (and spaces) including our “invisible periods” (that aren’t really invisible) which we deliberately place into our lyrics to force WhisperAI’s “--sentence” option to correctly process line breaks in a way that makes semantic sense
my $USE_WORDS_MODE                      =  1;                                # Checks for words that end in a period before removing periods from the end of each line
#  $MAX_KARAOKE_WIDTH_MINUS_ONE         = 24;								 # This system aims for a max width of 25
#  $MAX_KARAOKE_WIDTH_MINUS_ONE_TIMES_2 = $MAX_KARAOKE_WIDTH_MINUS_ONE * 2;  # used for formatting


################################################################################################################################################################################################################################################



###### SET INITIAL FLAGS: ######################################################################################################################################################################################################################

my $do_test_suite = 0;
my $hunt = 0;
my $filename;                                                                                          # Variable to hold the input file name
my $tmpLine;

###### PARSE COMMAND-LINE PARAMETERS: ##########################################################################################################################################################################################################

my $arg;
foreach $arg (@ARGV) {                                                                                 # Iterate over command-line arguments		#DEBUG: print "checking arg $arg\n";
    if    ($arg eq "-t" || $arg eq "--test"                           ) { $do_test_suite    = 1; }     # Check if —t or ——test             was passed; Run test suite if it was
    elsif ($arg eq "--hunt-for-corruption") { $hunt = 1; }
    elsif ($arg eq "-w" || $arg eq "--wordsw" || $arg eq "--WhisperAI") { $USE_WORDS_MODE   = 1; }     # Check if —w or ——words            was passed; Enable words mode if it was                                                                                
    elsif ($arg eq "-l" || $arg eq "--leave_censorship"               ) { $LEAVE_CENSORSHIP = 1; }     # Check if —l or ——leave_censorship was passed; Enable decensoring mode if it was                                                                                 
    elsif ($arg =~ /^(\-\-?|\/?)he?l?p?$/i)                             { &usage();        exit; }     # Provide usage directions in response to common help flags
    elsif (!$filename)                                                  { $filename    =   $arg; }     # Treat the first non-flag argument as the file name
}

# —————————————————————————————————————————————————————————————————————————————————————————————————————
# Test-suite-only mode
# —————————————————————————————————————————————————————————————————————————————————————————————————————

if ($do_test_suite) {
	&decensorship_test_suite;
	exit;
}

if ($hunt) {
    die "Usage: subtitle-postprocessor.pl --hunt-for-corruption <SRT file or directory>\n"
        unless defined $filename;
    exit hunt_for_corruption($filename);
}

################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################

# —————————————————————————————————————————————————————————————————————————————————————————————————————
# Validate the input file.
# —————————————————————————————————————————————————————————————————————————————————————————————————————

if (   !$filename) {                                                                                   # Ensure a file name was provided
    die "Error: No file specified.\nUse --help for usage instructions.\n";                             # Exit with error if no file is specified
}
if (!-e $filename) {                                                                                   # Check if the file exists
    die "Error: File '$filename' does not exist.\n";                                                   # Exit with error if the file does not exist
}

################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################

# —————————————————————————————————————————————————————————————————————————————————————————————————————
# Execute the program logic based on the selected mode.
# If words mode is active, load an exception list and handle advanced cases.
# Otherwise, perform a simple end-of-line period removal.
# The modifications are written back to the file inline.
# —————————————————————————————————————————————————————————————————————————————————————————————————————

my $document = read_subtitle($filename);
my $input = $document->{text};
($input) = repair_srt_boundaries($input) if $filename =~ /\.srt\z/i;
my $processed = '';
open my $out, '>:encoding(UTF-8)', \$processed or die "Cannot prepare processed subtitles: $!\n";

################################################################################################################################################################################################################################################

# Vanity and trolling:
my @greplines = split /(?<=\n)/, $input;
my $already_has_vanity = grep { /^\Q# Generated by Claire\E\s*$/ } @greplines;
if (!$already_has_vanity) {
	print $out                                "\n";
	print $out "# Generated by Claire"      . "\n";
	print $out "# Sawyer’s WhisperAI-based" . "\n";
	print $out "# transcription system."    . "\n";
	print $out "# Kill yourself, Trumpers." . "\n";
	print $out                                "\n";
}


################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################

# Read the whole file into memory to pre-process malformed SRTs
my @fixed;
my @lines     = @greplines;
my $block_num = 1;
my $state     = 'start';
my $buffer    = '';

foreach my $line (@lines) {
    chomp($line);

    if ($line =~ /^\s*#/) {
        push @fixed, $line;
        next;
    }

    next if $state eq 'start' && $line !~ /^\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}$/;

	if ($line =~ /^\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}$/) {
		if ($buffer ne '') {
			my @buf_lines = split(/\n/, $buffer);
			my $text_found = grep { $_ !~ /^\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}$/ && $_ !~ /^\s*$/ } @buf_lines;
			if ($text_found) {
				push @fixed, "$block_num";
				push @fixed, @buf_lines;
				push @fixed, '';
				$block_num++;
			}
		}
		$buffer = "$line\n";
		$state = 'text';
	}
    elsif ($state eq 'text') {
        next if $line =~ /^\d+$/;   # 💥 This line removes duplicate block numbers
        $buffer .= "$line\n";
    }
}

# Flush last buffer
if ($buffer ne '') {
    my @buf_lines = split(/\n/, $buffer);
    my $text_found = grep { $_ !~ /^\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}$/ && $_ !~ /^\s*$/ } @buf_lines;
    if ($text_found) {
        push @fixed, "$block_num";
        push @fixed, @buf_lines;
        push @fixed, '';
        $block_num++;
    }
}






# Now @fixed contains the cleaned-up subtitle lines.





if ($USE_WORDS_MODE) {                                                                                 # If words mode is enabled
    # Define a list of common exceptions where periods are preserved                                 									
    # —————————————————————————————————————————————————————————————————————————————————————————————————
    # Words mode processing loop:
    # - Preserve ellipses ("...")
    # - Preserve periods in exceptions
    # - Remove other end-of-line periods
    # —————————————————————————————————————————————————————————————————————————————————————————————————
    foreach $_ (@fixed) {																			   # Read the file line by line
        chomp;                                                                                         # Remove the newline for safer processing
		$tmpLine = &whisper_ai_postprocess($_,$LEAVE_CENSORSHIP,$REMOVE_PERIODS);
		$tmpLine = normalize_clock_times($tmpLine);
        print $out  "$tmpLine\n";                                                                      # Print the modified line to the output file
    }																							 	   
} else {                                                                                               # Default mode: blind period removal
    # —————————————————————————————————————————————————————————————————————————————————————————————————
    # Simple mode processing loop:
    # - Remove exactly one period from the end of the line and does nothign else
    # —————————————————————————————————————————————————————————————————————————————————————————————————
    foreach $_ (@fixed) {																			   # Read the file line by line
        chomp;                                                                                         # Remove the newline for safer processing
		#maybe not anymore!: $tmpLine = &whisper_ai_postprocess($_,$LEAVE_CENSORSHIP,$REMOVE_PERIODS); # don’t do our special WhisperAI-specific processing!
		$tmpLine = $_;
		$tmpLine = normalize_clock_times($tmpLine);
        $tmpLine =~ s/\.\s*$//;                                                                        # Remove exactly one trailing period —— because these are the “invisible periods” we add to the end of each line of downloaded lyrics, which cause WhisperAI’s --sentence parameter to work properly [vs improperly if you don’t add the “invisible” periods to the end of each line]																									   # do nothing else!
        print $out "$tmpLine\n";                                                                       # Print the modified line to the output file
    }
}

close $out or die "Cannot finish processing subtitles: $!\n";
replace_subtitle($filename, $document->{bytes}, subtitle_bytes($document, $processed));

sub normalize_clock_times {
	my ($text) = @_;
	$text =~ s/(?<![\w.])(\d{1,2})\.(\d{2})(\s*[ap]\.?m\.?)(?!\w)/$1:$2$3/gi;
	return $text;
}

sub read_bytes {
    my ($path) = @_;
    open my $file, '<:raw', $path or die "Cannot read $path: $!\n";
    local $/;
    my $bytes = <$file> // '';
    close $file or die "Cannot close $path: $!\n";
    return $bytes;
}

sub read_subtitle {
    my ($path) = @_;
    my $bytes = read_bytes($path);
    my $text = decode('UTF-8', $bytes, FB_CROAK | LEAVE_SRC);
    my $bom = $text =~ s/\A\x{FEFF}// ? "\xEF\xBB\xBF" : '';
    my $newline = $text =~ /\r\n/ ? "\r\n" : $text =~ /\r/ ? "\r" : "\n";
    $text =~ s/\r\n?/\n/g;
    return { bytes => $bytes, text => $text, bom => $bom, newline => $newline };
}

sub subtitle_bytes {
    my ($document, $encoded_text) = @_;
    $encoded_text =~ s/\n/$document->{newline}/g;
    return $document->{bom} . $encoded_text;
}

sub create_sibling {
    my ($base, $bytes) = @_;
    for my $n (0 .. 999) {
        my $path = $base;
        $path =~ s/(\.[^.\/\\]+)\z/ ($n)$1/ if $n;
        if (sysopen my $file, $path, O_WRONLY | O_CREAT | O_EXCL) {
            binmode $file, ':raw' or die "Cannot set binary mode for $path: $!\n";
            print {$file} $bytes or die "Cannot write $path: $!\n";
            close $file or die "Cannot close $path: $!\n";
            return $path;
        }
        next if $!{EEXIST};
        die "Cannot create $path: $!\n";
    }
    die "Cannot reserve a filename for $base\n";
}

sub replace_subtitle {
    my ($path, $original, $updated) = @_;
    return if $updated eq $original;
    die "Subtitle changed on disk. Review it again before saving.\n" unless read_bytes($path) eq $original;
    my $backup = create_sibling("$path.bak." . strftime('%Y%m%d%H%M', localtime)
                                . '.replaced-by-chatgpt.bak', $original);
    die "Could not verify $backup. Original subtitles preserved.\n" unless read_bytes($backup) eq $original;
    my $stage = create_sibling("$path.tmp", $updated);
    die "Could not verify $stage. Original subtitles preserved.\n" unless read_bytes($stage) eq $updated;
    die "Subtitle changed while saving. Review it again before saving.\n" unless read_bytes($path) eq $original;
    rename $stage, $path or die "Cannot replace $path: $!\nVerified backup at $backup\n";
    return $backup;
}

sub timestamp_ms {
    my ($time) = @_;
    my ($hours, $minutes, $seconds, $fraction) = split /[:,]/, $time;
    return (($hours * 60 + $minutes) * 60 + $seconds) * 1000 + $fraction;
}

sub srt_cue {
    my ($block) = @_;
    my $stamp = qr/[0-9]{2,}:[0-5][0-9]:[0-5][0-9],[0-9]{3}/;
    my ($heading, $number, $start, $end, $lyrics, $tail) =
        $block =~ /\A(\n?(?:[ \t]*([0-9]+)[ \t]*\n)?[ \t]*($stamp)[ \t]*-->[ \t]*($stamp)[ \t]*\n)(.*?)(\n*)\z/s;
    return unless defined $lyrics && $lyrics =~ /\S/
        && $lyrics !~ /^[ \t]*[0-9]{2,}:[^\n]*-->/m;
    return { heading => $heading, label => $number, start => timestamp_ms($start),
             end => timestamp_ms($end), text => $lyrics, tail => $tail };
}

sub cue_text_key {
    my ($text) = @_;
    $text =~ s/\s+/ /g;
    $text =~ s/\A | \z//g;
    return lc $text;
}

sub repair_srt_boundaries {
    my ($text) = @_;
    # Capture separators so an interactive save preserves unrelated blocks.
    my @parts = split /(\n(?:[ \t]*\n)+)/, $text, -1;
    my (@changes, @manual);
    my ($previous, $ordinal);
    for (my $i = 0; $i < @parts; $i += 2) {
        my $cue = srt_cue($parts[$i]);
        if (!$cue) {
            if ($parts[$i] =~ /\S/) {
                push @manual, 'A block has unrecognized timing. Review it manually.'
                    if $parts[$i] =~ /^[ \t]*[0-9]+:[^\n]*-->/m;
                $previous = undef;
            }
            next;
        }
        ++$ordinal;
        $cue->{label} //= $ordinal;
        $cue->{part} = $i;
        my $zero_length = $cue->{start} == $cue->{end};
        my $matches_previous = $previous && $cue->{end} == $previous->{end}
            && ($cue->{start} == $previous->{start} || $zero_length);
        if (!$matches_previous) {
            if ($cue->{start} >= $cue->{end}) {
                push @manual, $zero_length
                    ? "Cue $cue->{label} has zero duration and no preceding cue at its boundary."
                    : "Cue $cue->{label} ends before it starts.";
                $previous = undef;
            } else {
                $previous = $cue;
            }
            next;
        }

        my $at = $previous->{part};
        my $before = $parts[$at] . "\n\n" . $parts[$i];
        # Correct the known stray transcription digit in the merged lyric.
        my $fragment = $cue->{text};
        $fragment =~ s/\b(drool)1\b/$1/ig;
        $previous->{text} =~ s/\b(drool)1\b/$1/ig;
        my $key = cue_text_key($fragment);
        my $seen = $previous->{seen} //= { cue_text_key($previous->{text}) => 1 };
        if ($key ne cue_text_key($previous->{text}) && !$seen->{$key}) {
            $previous->{text} =~ s/\s+\z//;
            $fragment =~ s/\A\s+//;
            $previous->{text} .= ' ' . $fragment;
        }
        $seen->{$key} = 1;
        if ($i + 1 == @parts) {
            $parts[$at + 1] = '';
            $previous->{tail} = $cue->{tail};
        } else {
            $parts[$i + 1] = '';
        }
        $parts[$at] = $previous->{heading} . $previous->{text} . $previous->{tail};
        push @changes, [$before, $parts[$at]];
        $parts[$i] = '';
    }
    return (join('', @parts), \@changes, \@manual);
}

sub is_linked_path {
    my ($path) = @_;
    return 1 if -l $path;
    return 0 unless $^O eq 'MSWin32';
    require Win32::File;
    my $attributes = 0;
    return Win32::File::GetAttributes($path, $attributes) && ($attributes & 0x400);
}

sub hunt_for_corruption {
    my ($path) = @_;
    my $root = abs_path($path);
    die "Cannot find $path\n" unless defined $root;
    my @files;
    if (-d $root) {
        find({ no_chdir => 1, wanted => sub {
            my $entry = $File::Find::name;
            if ($entry ne $root && is_linked_path($entry)) {
                $File::Find::prune = 1 if -d $entry;
                return;
            }
            push @files, $entry if $entry =~ /\.srt\z/i && -f $entry;
        }}, $root);
    } elsif (-f $root && $root =~ /\.srt\z/i) {
        @files = ($root);
    } else {
        die "Choose an SRT file or a directory containing SRT files.\n";
    }

    local $| = 1;
    my ($scanned, $saved, $errors) = (0, 0, 0);
    for my $file (sort @files) {
        ++$scanned;
        my $document = eval { read_subtitle($file) };
        if (!$document) {
            warn "$file\n$@";
            ++$errors;
            next;
        }
        my ($repaired, $changes, $manual) = repair_srt_boundaries($document->{text});
        next unless @$changes || @$manual;
        print "\n$file\n";
        print "$_\n" for @$manual;
        next unless @$changes;
        for my $change (@$changes) {
            print "\nBefore\n$change->[0]\n\nAfter\n$change->[1]\n";
        }
        print "\nApply these repairs? [y/N/q] ";
        my $answer = <STDIN>;
        last if !defined($answer) || $answer =~ /\A[ \t]*(?:q|quit)\s*\z/i;
        next unless $answer =~ /\A[ \t]*(?:y|yes)\s*\z/i;
        my $backup = eval {
            die "Subtitle is now a linked file. Review its current path.\n" if is_linked_path($file);
            replace_subtitle($file, $document->{bytes}, subtitle_bytes($document, encode('UTF-8', $repaired)));
        };
        if ($@) {
            warn "$file\n$@";
            ++$errors;
        } else {
            ++$saved;
            print "Saved $file\nBackup at $backup\n";
        }
    }
    print "\nScanned $scanned SRT files. Saved $saved. Errors $errors.\n";
    return $errors ? 1 : 0;
}

################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################

sub usage {
	print <<'USAGE';                                                                               # Print usage instructions and exit
    Usage: perl subtitle-postprocessor.pl [options] <file>
           perl subtitle-postprocessor.pl --hunt-for-corruption <SRT file or directory>
    
    Options:
      -w, --WhisperAI, --words      Enable advanced processing mode (created with WhisperAI-transcribed audio in mind)
      -L, --leave_censorship        Disable the uncensoring of censored words
      -h, --help, -h, ?, /?, help   Display this help message.

      -t, --test                    Run test suite
      --hunt-for-corruption        Review SRT timing repairs for a file or a directory tree.
                                    Applies only the displayed fixes, after approval.

    Changes to an existing file create a verified sibling backup.

    Description:
        Default  mode:                 Removes exactly one period from the end of each line, no exceptions.
        Advanced mode (--words, -w):   Preserves periods in common abbreviations (e.g., "Mr.", "Dr.") and ellipses ("..."),
		                               decensors c*ensor*d w*rds, fixes bad character encoding, too-many-times-repeated characters
		                               fixes mis-hyphenated words, removes WhisperAI-specific hallucinations, removes lyric website spam
USAGE
    exit;                                                                                          # Exit after showing usage information
}

################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################
################################################################################################################################################################################################################################################






### sub whisper_ai_postprocess {
### 	my $s=$_[0];
### 	
### 	################ CHAR-BASED CHARACTER FIXES: ############### 
### 	$s = &limit_repeats($s, $MAX_KARAOKE_WIDTH_MINUS_ONE - 4);								                             # Fix lines like “Noooooooooooooooooooooooooooooooooooo” from being wider than our subtitle length
### 	$s =~ s/\-\-([^>])/—$1/g;																	                         # fix “--” which is an archaic way of representing “—” ... Although this really should be turned into “——” if we are in a monospaced situation
### 	$s =~ s/[â′'`]/’/ig;																		                         # not-smart apostrophes and misrepresentations thereof
### 	$s =~ s/â€™/’/g;
### 	$s =~ s/€™/’/g;
### 	$s =~ s/!“/!”/g;																			                         # copied from lyric-postprocessor: kludge bug fix
### 	$s =~ s/„/”/g;
### 	#$s =~ s/’’/’/g;
### 	$s =~ s/^†/“/g;																										 #\__  WhisperAI keeps using the † symbol instead of “ for some reason
### 	$s =~ s/ †/ “/g;																									 #/
### 
### 																						                            
### 																							                            
### 	################ WORD-BASED PUNCTUATION FIXES: ################ 							                         
### 	$s =~ s/self \-righteous/self-righteous/g;													                         # 1)    proof of concept: fix hyphenated words that have an erroneous space before the hyphen
### 	$s =~ s/([a-z]) (\-)([a-z])/$1$2$3/ig;														                         # 2) generalized version: turn things like “double -dutch” back into “double-dutch”, since Whisper AI seems to do this
### 																							                            
### 	################ WORD-BASED WORD FIXES: ################ 								                            
### 	$s =~ s/our selves/ourselves/g;														                                 # common grammatical mistake
### 	$s =~ s/\bwont\b/won’t/gi;																                            
### 																							                            
### 	################ LINE-BASED FIXES: ################ 									                            
### 	if (!$LEAVE_CENSORSHIP) { $s =  &de_censor($s); }  																	# remove censorship —— see —t option for testing the decensoring code
### 																							                            
### 	################ LINE-BASED FIXES: WHISPER-AI HALLUCATIONS ################
### 	for my $re (@hallucination_patterns) { $s =~ s/$re//gi; }
### 	$s =~ s/Thank you for watching[\.!]*//ig;																			  # 202604: this one keeps showing up so trying to fix it a second time as a kludge
### 	
### 	################ LINE-BASED FIXES: LYRIC WEBSITE SPAM: ################						# If our code was more honest, this would be in a separate function as it’s not *directly* related to WhisperAI postprocessing, and more of an artifact of downloading lyrics from websites with autodownloaders like “LyricsGenius.exe”
### 	$s =~ s/\*? (No|\[(duble|metrolyrics|lyrics[a-z]+|lyrics4all|sing365|[a-z\d]+lyrics[a-z\d]*|\[[a-z0-9]+ )\]) filter used//i;
### 	$s =~ s/\*? ?Downloaded from: http:\/\/[a-z0-9_\-.\/]+//i;
### 	$s =~ s/\*? ?Downloaded from: http:\/\/[^ ]+//i;
### 	$s =~ s/Get tickets as low as \$[\d\.]+//i;
### 	$s =~ s/Album tracklist with lyrics//;
### 	$s =~ s/^(.*[a-zA-Z])Embed\.?$/$1/i;														# common junk found in downloaded lyrics
### 	$s =~ s/You might also like//i;																# common junk found in downloaded lyrics
### 
### 	########## LINE-BASED PUNCTUATION FIXES: RELATED TO MY AI-MUSIC-TRANSCRIPTION SYSTEM: ########## 
### 	$s =~ s/^, *$//;																		    # remove leading comma like “, a line of text”
### 	if ($REMOVE_PERIODS == 1) {	
### 			if    ( $s =~ /\.\.\.\s*$/) { $s =~ s/\.\.\.\.$/.../; }                             # Check if line ends with ellipses (“..."), if so, don’t use our period-removal code, but DO change a line ending in “....” to “...”
### 			elsif ( $s =~ /(\b(?:$period_removal_exceptions_regex))\.\s*$/i) { }                               # Otherwise, check if the line ends with a recognized exception (“Ms.”)
### 			else  { $s =~ s/\.\s*$//;}															# Remove a single trailing period (and spaces) including our “invisible periods”
### 	}                                                
### 		  
### 	return($s);
### }
### 
### 
### 

