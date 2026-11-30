#! /bin/sh

if [ ! -e tt ] && [ ! -L tt ]; then
    cp -R /ttsetup/tt-support-tools tt
fi
