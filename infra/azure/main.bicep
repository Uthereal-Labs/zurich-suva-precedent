@description('Azure region for all resources.')
param location string = resourceGroup().location

@description('Short prefix for resource names (lowercase alphanumeric).')
@minLength(2)
@maxLength(9)
param namePrefix string = 'suva'

@description('PostgreSQL administrator login name.')
param postgresAdminUser string = 'suva'

@description('PostgreSQL administrator password.')
@secure()
param postgresAdminPassword string

@description('PostgreSQL Flexible Server SKU name.')
param postgresSkuName string = 'Standard_B1ms'

@description('API key for the Apertus LLM endpoint.')
@secure()
param llmApiKey string = ''

@description('Model name passed in LLM_NAME.')
param llmName string = 'apertus-v1-5-70b'

@description('Base URL passed in LLM_BASE_URL.')
param llmBaseUrl string = 'https://gateway.keera.ch/api/v1'

@description('Enable background law watch refresh (on or off).')
@allowed(['on', 'off'])
param suvaLawWatch string = 'on'

@description('FX harness wire protocol.')
param fxProtocol string = 'openai-chat-completions'

@description('FX system message handling.')
param fxSystemMessages string = 'merged'

@description('FX reasoning effort level.')
param fxEffort string = 'low'

@description('Enable Caddy basic authentication on suva-web (on or off).')
@allowed(['on', 'off'])
param suvaAuth string = 'off'

@description('Basic auth username when suvaAuth is on.')
param suvaAuthUser string = ''

@description('Bcrypt password hash for basic auth when suvaAuth is on.')
@secure()
param suvaAuthHash string = ''

@description('Container image tag for suva-api and suva-web.')
param imageTag string = 'latest'

@description('Full container image for suva-api. Defaults to the ACR image.')
param apiImage string = ''

@description('Full container image for suva-web. Defaults to the ACR image.')
param webImage string = ''

@description('Deploy container apps and the db-load job. Set to false on first run to provision ACR and storage first.')
param deployApps bool = true

var uniqueSuffix = uniqueString(resourceGroup().id)
var acrPullRoleId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'
var sanitizedPrefix = toLower(replace(namePrefix, '-', ''))
var acrName = '${sanitizedPrefix}acr${uniqueSuffix}'
var storageAccountName = '${sanitizedPrefix}st${uniqueSuffix}'
var postgresServerName = '${namePrefix}-pg-${uniqueSuffix}'
var logAnalyticsName = '${namePrefix}-logs-${uniqueSuffix}'
var managedEnvName = '${namePrefix}-env'
var identityName = '${namePrefix}-acr-pull'

var resolvedApiImage = empty(apiImage) ? '${acr.properties.loginServer}/suva-api:${imageTag}' : apiImage
var resolvedWebImage = empty(webImage) ? '${acr.properties.loginServer}/suva-web:${imageTag}' : webImage
var databaseUrl = 'postgresql+psycopg://${uriComponent(postgresAdminUser)}:${uriComponent(postgresAdminPassword)}@${postgresServer.properties.fullyQualifiedDomainName}:5432/suva?sslmode=require'

var apiSecrets = concat(
  [
    {
      name: 'suva-database-url'
      value: databaseUrl
    }
  ],
  empty(llmApiKey)
    ? []
    : [
        {
          name: 'llm-api-key'
          value: llmApiKey
        }
      ]
)

var apiEnv = concat(
  [
    {
      name: 'SUVA_DATABASE_URL'
      secretRef: 'suva-database-url'
    }
    {
      name: 'LLM_NAME'
      value: llmName
    }
    {
      name: 'LLM_BASE_URL'
      value: llmBaseUrl
    }
    {
      name: 'SUVA_LAW_WATCH'
      value: suvaLawWatch
    }
    {
      name: 'FX_PROTOCOL'
      value: fxProtocol
    }
    {
      name: 'FX_SYSTEM_MESSAGES'
      value: fxSystemMessages
    }
    {
      name: 'FX_EFFORT'
      value: fxEffort
    }
  ],
  empty(llmApiKey)
    ? []
    : [
        {
          name: 'LLM_API_KEY'
          secretRef: 'llm-api-key'
        }
      ]
)

var webSecrets = suvaAuth == 'on' && !empty(suvaAuthHash)
  ? [
      {
        name: 'suva-auth-hash'
        value: suvaAuthHash
      }
    ]
  : []

var webEnv = concat(
  [
    {
      name: 'SUVA_SITE'
      value: ':80'
    }
    {
      name: 'SUVA_API_UPSTREAM'
      value: 'suva-api'
    }
    {
      name: 'SUVA_AUTH'
      value: suvaAuth
    }
  ],
  suvaAuth == 'on' && !empty(suvaAuthUser) && !empty(suvaAuthHash)
    ? [
        {
          name: 'SUVA_AUTH_USER'
          value: suvaAuthUser
        }
        {
          name: 'SUVA_AUTH_HASH'
          secretRef: 'suva-auth-hash'
        }
      ]
    : []
)

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logAnalyticsName
  location: location
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: identityName
  location: location
}

resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: acrName
  location: location
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
  }
}

resource acrPullRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: acr
  name: guid(acr.id, identity.id, acrPullRoleId)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleId)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource storageAccount 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageAccountName
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    accessTier: 'Hot'
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }

  resource fileService 'fileServices' = {
    name: 'default'

    resource share 'shares' = {
      name: 'suva-data'
      properties: {
        shareQuota: 100
      }
    }
  }
}

resource postgresServer 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: postgresServerName
  location: location
  sku: {
    name: postgresSkuName
    tier: 'Burstable'
  }
  properties: {
    administratorLogin: postgresAdminUser
    administratorLoginPassword: postgresAdminPassword
    version: '17'
    storage: {
      storageSizeGB: 32
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
  }

  resource allowAzure 'firewallRules' = {
    name: 'AllowAllAzureServicesAndResourcesWithinAzureIps'
    properties: {
      startIpAddress: '0.0.0.0'
      endIpAddress: '0.0.0.0'
    }
  }

  resource suvaDb 'databases' = {
    name: 'suva'
    properties: {
      charset: 'UTF8'
      collation: 'en_US.utf8'
    }
  }
}

resource managedEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: managedEnvName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }

  resource dataStorage 'storages' = {
    name: 'suva-data'
    properties: {
      azureFile: {
        accountName: storageAccount.name
        accountKey: storageAccount.listKeys().keys[0].value
        shareName: storageAccount::fileService::share.name
        accessMode: 'ReadWrite'
      }
    }
  }
}

resource apiApp 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: 'suva-api'
  location: location
  dependsOn: [
    acrPullRole
    postgresServer::suvaDb
    postgresServer::allowAzure
  ]
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: managedEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        targetPort: 8800
        transport: 'auto'
        // suva-web calls http://suva-api inside the environment. Without this, the ingress redirects HTTP to HTTPS.
        allowInsecure: true
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: identity.id
        }
      ]
      secrets: apiSecrets
    }
    template: {
      volumes: [
        {
          name: 'suva-data'
          storageName: managedEnv::dataStorage.name
          storageType: 'AzureFile'
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 1
      }
      containers: [
        {
          name: 'api'
          image: resolvedApiImage
          resources: {
            cpu: json('1.0')
            memory: '2Gi'
          }
          env: apiEnv
          volumeMounts: [
            {
              volumeName: 'suva-data'
              mountPath: '/app/data'
            }
          ]
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: '/api/health'
                port: 8800
              }
              initialDelaySeconds: 5
              periodSeconds: 5
              failureThreshold: 24
            }
            {
              type: 'Liveness'
              httpGet: {
                path: '/api/health'
                port: 8800
              }
              periodSeconds: 30
              failureThreshold: 3
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/api/health'
                port: 8800
              }
              periodSeconds: 10
              failureThreshold: 3
            }
          ]
        }
      ]
    }
  }
}

resource webApp 'Microsoft.App/containerApps@2024-03-01' = if (deployApps) {
  name: 'suva-web'
  location: location
  dependsOn: [
    acrPullRole
    apiApp
  ]
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: managedEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 80
        transport: 'auto'
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: identity.id
        }
      ]
      secrets: webSecrets
    }
    template: {
      scale: {
        minReplicas: 1
        maxReplicas: 2
      }
      containers: [
        {
          name: 'web'
          image: resolvedWebImage
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: webEnv
        }
      ]
    }
  }
}

resource dbLoadJob 'Microsoft.App/jobs@2024-03-01' = if (deployApps) {
  name: 'suva-db-load'
  location: location
  dependsOn: [
    acrPullRole
    postgresServer::suvaDb
    postgresServer::allowAzure
  ]
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  properties: {
    environmentId: managedEnv.id
    configuration: {
      triggerType: 'Manual'
      replicaTimeout: 1800
      replicaRetryLimit: 1
      manualTriggerConfig: {
        parallelism: 1
        replicaCompletionCount: 1
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: identity.id
        }
      ]
      secrets: [
        {
          name: 'suva-database-url'
          value: databaseUrl
        }
      ]
    }
    template: {
      volumes: [
        {
          name: 'suva-data'
          storageName: managedEnv::dataStorage.name
          storageType: 'AzureFile'
        }
      ]
      containers: [
        {
          name: 'db-load'
          image: resolvedApiImage
          command: [
            'python'
            '-m'
            'suva.db.load'
            '/app/data'
          ]
          resources: {
            cpu: json('1.0')
            memory: '2Gi'
          }
          env: [
            {
              name: 'SUVA_DATABASE_URL'
              secretRef: 'suva-database-url'
            }
          ]
          volumeMounts: [
            {
              volumeName: 'suva-data'
              mountPath: '/app/data'
            }
          ]
        }
      ]
    }
  }
}

output webUrl string = deployApps ? 'https://${webApp!.properties.configuration.ingress.fqdn}' : ''
output acrLoginServer string = acr.properties.loginServer
output storageAccountName string = storageAccount.name
output postgresHost string = postgresServer.properties.fullyQualifiedDomainName
