Name:           steam-launcher-sync
Version:        1.1.0
Release:        1%{?dist}
Summary:        Keep installed Steam games visible in XDG application launchers

License:        MIT
URL:            https://github.com/LiveDieRepeatDev/steam-launcher-sync
Source0:        %{url}/archive/v%{version}/%{name}-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  pyproject-rpm-macros
BuildRequires:  python3-setuptools
BuildRequires:  python3-wheel

Requires:       python3
Requires:       python3-vdf
Requires:       python3-pillow
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita
Requires:       systemd
Recommends:     steam

%description
steam-launcher-sync creates launcher entries for installed Steam games and
keeps them updated. Steam writes a desktop file only when a shortcut is
created, so launchers that read XDG application entries can miss installed
games. Running the program with no arguments opens a graphical interface.

%prep
%autosetup

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files steam_launcher_sync
install -Dm644 packaging/steam-launcher-sync.desktop \
  %{buildroot}%{_datadir}/applications/steam-launcher-sync.desktop

%files -f %{pyproject_files}
%license LICENSE
%doc README.md
%{_bindir}/steam-launcher-sync
%{_datadir}/applications/steam-launcher-sync.desktop

%changelog
* Tue Dec 29 2026 LiveDieRepeatDev <calebwarta@icloud.com> - 1.1.0-1
- Package steam-launcher-sync 1.1.0 for Fedora.
