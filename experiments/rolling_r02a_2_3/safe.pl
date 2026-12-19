use strict;
use warnings FATAL => 'all';
use Fcntl qw(:DEFAULT :flock :mode);
use File::Path qw(remove_tree);
use Cwd qw(realpath);
use Time::HiRes qw(time);

umask 0077;
my $root="/var/tmp/r02a23-$<";
my ($mode,$id,$extra)=@ARGV;
sub dir {
    my ($path,$host)=@_;
    my @s=lstat $path or die "missing\n";
    die "redirection\n" unless S_ISDIR($s[2]) && realpath($path) eq $path;
    die "ownership\n" unless $host || ($s[4]==$< && ($s[2]&07777)==0700);
    return "$s[0]:$s[1]";
}
sub enumerate {
    my ($path,$host,$fault)=@_;
    dir($path,$host);
    opendir my $h,$path or die "inaccessible\n";
    my @names;
    while (1) {
        $!=0;
        my $name=readdir $h;
        die "enumeration\n" if $fault || (!defined($name) && $!);
        last unless defined $name;
        push @names,$name if $name ne '.' && $name ne '..';
    }
    closedir $h or die "close\n";
    return @names;
}
sub empty {
    my @names=enumerate(@_);
    die "nonempty\n" if @names;
}
if ($mode eq 'host' || $mode eq 'empty') {
    empty($id,$mode eq 'host',0);
    exit;
}
die "invalid id\n" unless $id =~ /\A[0-9a-f]{32}\z/;
mkdir $root,0700 unless -e $root;
dir($root);
my $run="$root/$id";
my $mark="$run/lease";
sub note {
    my ($label)=@_;
    sysopen my $out,"$root/$id.$label",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600 or die "evidence\n";
    print $out "R02-A.2.3 $id $label ".int(time)."\n";
    close $out or die;
}
if ($mode eq 'init') {
    mkdir $run,0700 or die "collision\n";
    my $identity=dir($run);
    sysopen my $f,$mark,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600 or die;
    print $f "r023 $id $identity\n";
    close $f or die;
    exit;
}
sub lease {
    my $identity=dir($run);
    sysopen my $f,$mark,O_RDWR|O_NOFOLLOW or die "foreign\n";
    my @s=stat $f;
    die "lease\n" unless S_ISREG($s[2]) && $s[3]==1 && $s[4]==$< && ($s[2]&07777)==0600;
    flock($f,LOCK_EX|LOCK_NB) or die "active\n";
    local $/;
    die "marker\n" unless <$f> eq "r023 $id $identity\n";
    return $f;
}
if ($mode eq 'recover' || $mode eq 'finish' || $mode eq 'failed') {
    my $lock=lease();
    my @entries=enumerate($run);
    my %allowed=map {$_=>1} qw(lease public scratch private deps runtime.tsv network.hex probe.py
        sitecustomize.py pyvenv.cfg denied filter tests runtime.tar);
    for my $entry (@entries) {
        die "foreign entry\n" unless $allowed{$entry};
        my @s=lstat "$run/$entry" or die;
        die "unsafe entry\n" if $s[4]!=$< || !(S_ISDIR($s[2]) || S_ISREG($s[2]));
    }
    note($mode) unless $mode eq 'finish';
    # Removal is confined to this dedicated, identity-bound synthetic run.
    # File::Path unlinks nested symlinks without following their targets.
    remove_tree($run,{safe=>1,error=>\my $errors});
    die "cleanup\n" if @$errors || lstat($run);
    print "CLEAN $id $mode\n";
    exit;
}
die "test mode\n" unless $mode eq 'tests';
dir($run);
my $t="$run/tests";
mkdir $t or die;
sub trial {
    my ($name,$wanted,$code)=@_;
    my $start=time;
    eval { $code->() };
    die "unexpected test outcome $name $@" unless $@ eq $wanted;
    printf "CASE %s PASS %.8f\n",$name,time-$start;
}
trial('empty','',sub { empty($t) });
trial('missing',"missing\n",sub { empty("$t/no") });
trial('enumeration_failure',"enumeration\n",sub { empty($t,0,1) });
mkdir "$t/blocked",0000 or die;
trial('inaccessible',"inaccessible\n",sub { empty("$t/blocked",1) });
chmod 0700,"$t/blocked" or die;
symlink "$t/blocked","$t/link" or die;
trial('symlink',"redirection\n",sub { empty("$t/link") });
mkdir "$t/blocked/sub" or die;
trial('redirected_parent',"redirection\n",sub { empty("$t/link/sub") });
trial('nonempty',"nonempty\n",sub { empty($t) });
trial('active_lease',"active\n",sub { lease() });
