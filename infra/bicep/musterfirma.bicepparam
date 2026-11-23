// SPDX-License-Identifier: Apache-2.0
using 'main.bicep'

param config = loadJsonContent('../config/musterfirma.json')

// Object ID of the CI service principal that deploys agents (C-REG-01). Empty skips the role assignment.
param deploymentPrincipalId = ''
