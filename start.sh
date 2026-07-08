#!/bin/bash

# Launch point for setting up the system

# Install ansible so we can run all the playbooks
pip3 install ansible

# Run ansible playbook to retrieve essential tools
ansible-playbook playbooks/apps.yml
ansible-playbook playbooks/libs.yml
ansible-playbook playbooks/terminal.yml
ansible-playbook playbooks/pentest.yml
ansible-playbook playbooks/ai-tools.yml

# Configure 1Password
bash setup-1password.sh
