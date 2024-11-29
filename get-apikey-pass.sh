#!/bin/bash

# Sign in to 1Password
eval $(op signin)

# Retrieve the Ansible Vault password
VAULT_PASSWORD=$(op read "op://Personal/dotfiles api key/password")

# Run the Ansible playbook with the vault password
echo "$VAULT_PASSWORD" > vault_pass.txt
ansible-playbook playbooks/templates.yml --vault-password-file vault_pass.txt

# Clean up
rm vault_pass.txt
