use strict;
use warnings FATAL => 'all';
use Digest::SHA;
use Cwd qw(realpath);
use File::Basename qw(dirname);
use Fcntl qw(:mode O_RDONLY O_NOFOLLOW);

# Never follow a link while walking a dependency root.
my $base = dirname(dirname(realpath('.venv/bin/python')));
my $deps = shift // die;
my %versions;
sub walk {
    my ($path,$name)=@_;
    die "unsafe inventory label" if $name =~ /[\r\n\t]/;
    my @s=lstat $path or die "stat";
    if (S_ISDIR($s[2])) {
        opendir my $dh,$path or die "directory";
        my @entries=sort grep {$_ ne '.' && $_ ne '..'} readdir $dh;
        closedir $dh or die;
        walk("$path/$_","$name/$_") for @entries;
    } elsif (S_ISLNK($s[2])) {
        my $link=readlink $path // die;
        die "package redirect" if $name =~ m{^deps/};
        print Digest::SHA::sha256_hex("link\0$link"),"\tlink\t$name\n";
    } elsif (S_ISREG($s[2])) {
        sysopen my $fh,$path,O_RDONLY|O_NOFOLLOW or die "file";
        my $sha=Digest::SHA->new(256)->addfile($fh)->hexdigest;
        print "$sha\tfile\t$name\n";
        if ($name =~ m{^deps/[^/]+\.dist-info/METADATA$}) {
            seek $fh,0,0 or die;
            my ($pkg,$ver);
            while (<$fh>) {
                $pkg=lc $1 if /^Name: (\S+)/;
                $ver=$1 if /^Version: (\S+)/;
                last if $pkg && $ver;
            }
            $pkg =~ s/[-_.]+/-/g;
            die if exists $versions{$pkg};
            $versions{$pkg}=$ver;
        }
        close $fh or die;
    } else {die "nonregular runtime entry"}
}
walk("$base/bin/python3.12","runtime/bin/python3.12");
walk("$base/lib","runtime/lib");
walk("/usr/lib/x86_64-linux-gnu","system/lib");
walk("/usr/lib64","system/lib64");
walk("/usr/bin/bwrap","tools/bwrap");
walk("experiments/rolling_r02a_2_3/network.hex","policy/network.hex");
walk($deps,"deps");
open my $lock,'<','requirements.lock' or die;
my %required=(pip=>'26.3');
while (<$lock>) {
    next if /^\s*(#|$)/;
    /^(\S+?)==(\S+)\s*$/ or die "pin syntax";
    my ($p,$v)=(lc $1,$2);
    $p =~ s/[-_.]+/-/g;
    $required{$p}=$v;
}
die "package set" if keys(%versions)!=keys(%required);
for (sort keys %required) {
    die "package version $_" unless $versions{$_} eq $required{$_};
    print "version\t$_\t$versions{$_}\n";
}
