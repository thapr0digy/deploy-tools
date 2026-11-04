#!/usr/bin/env bash
# Ansible vault password client: prints the password to stdout so it never
# touches disk. Used via --vault-password-file ./vault-pass.sh
exec op read "op://Personal/dotfiles api key/password"
