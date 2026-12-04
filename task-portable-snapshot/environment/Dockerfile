FROM python:3.12.9-slim-bookworm@sha256:48a11b7ba705fd53bf15248d1f94d36c39549903c5d59edcfa2f3f84126e7b44
RUN sed -i \
    -e 's@http://deb.debian.org/debian-security@https://snapshot.debian.org/archive/debian-security/20261203T000000Z@g' \
    -e 's@http://deb.debian.org/debian@https://snapshot.debian.org/archive/debian/20261203T000000Z@g' \
    /etc/apt/sources.list.d/debian.sources \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends tmux asciinema \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY input.txt /app/input.txt
