export type Maybe<T> = T | null;
export type InputMaybe<T> = Maybe<T>;
/** All built-in and custom scalars, mapped to their actual values */
export type Scalars = {
  ID: { input: string; output: string; }
  String: { input: string; output: string; }
  Boolean: { input: boolean; output: boolean; }
  Int: { input: number; output: number; }
  Float: { input: number; output: number; }
  /** Date with time (isoformat) */
  DateTime: { input: string; output: string; }
  /** The `JSON` scalar type represents JSON values as specified by [ECMA-404](https://ecma-international.org/wp-content/uploads/ECMA-404_2nd_edition_december_2017.pdf). */
  JSON: { input: unknown; output: unknown; }
};

export type AbTest = {
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
  promptId?: Maybe<Scalars['String']['output']>;
  startedAt?: Maybe<Scalars['DateTime']['output']>;
  status: Scalars['String']['output'];
  trafficSplit: Scalars['Int']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type AbTestCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<AbTestEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type AbTestCreateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  name: Scalars['String']['input'];
  promptId?: InputMaybe<Scalars['String']['input']>;
  trafficSplit?: InputMaybe<Scalars['Int']['input']>;
  variants?: InputMaybe<Scalars['JSON']['input']>;
};

/** An edge in a connection. */
export type AbTestEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: AbTest;
};

export type AbTestResult = {
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  id: Scalars['ID']['output'];
  input: Scalars['String']['output'];
  latencyMs?: Maybe<Scalars['Int']['output']>;
  output: Scalars['String']['output'];
  score?: Maybe<Scalars['Float']['output']>;
  testId: Scalars['ID']['output'];
  tokensUsed?: Maybe<Scalars['Int']['output']>;
  userFeedback?: Maybe<Scalars['String']['output']>;
  variantId: Scalars['String']['output'];
};

export type AbTestResultInput = {
  input: Scalars['String']['input'];
  latencyMs?: InputMaybe<Scalars['Int']['input']>;
  output: Scalars['String']['input'];
  score?: InputMaybe<Scalars['Float']['input']>;
  tokensUsed?: InputMaybe<Scalars['Int']['input']>;
  userFeedback?: InputMaybe<Scalars['String']['input']>;
  variantId: Scalars['String']['input'];
};

export type AbTestResults = {
  testId: Scalars['ID']['output'];
  variants: Array<AbTestVariantResult>;
  winner?: Maybe<Scalars['ID']['output']>;
};

export type AbTestVariant = {
  content?: Maybe<Scalars['String']['output']>;
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['ID']['output'];
  isControl: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  testId: Scalars['ID']['output'];
};

export type AbTestVariantCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<AbTestVariantEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type AbTestVariantEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: AbTestVariant;
};

export type AbTestVariantResult = {
  avgLatencyMs?: Maybe<Scalars['Int']['output']>;
  avgScore?: Maybe<Scalars['Float']['output']>;
  avgTokens?: Maybe<Scalars['Int']['output']>;
  maxScore?: Maybe<Scalars['Float']['output']>;
  minScore?: Maybe<Scalars['Float']['output']>;
  negativeFeedback: Scalars['Int']['output'];
  positiveFeedback: Scalars['Int']['output'];
  totalRuns: Scalars['Int']['output'];
  variant: AbTestVariant;
};

export type AbTestVariantUpdateInput = {
  content?: InputMaybe<Scalars['String']['input']>;
  isControl?: InputMaybe<Scalars['Boolean']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
};

export type AdminAuditEntry = {
  action?: Maybe<Scalars['String']['output']>;
  actor?: Maybe<Scalars['String']['output']>;
  at?: Maybe<Scalars['DateTime']['output']>;
  detail?: Maybe<Scalars['JSON']['output']>;
};

export type AdminSettings = {
  adminEmail?: Maybe<Scalars['String']['output']>;
  audit: Array<AdminAuditEntry>;
  authMode: Scalars['String']['output'];
  mode: Scalars['String']['output'];
  modeChangeNote: Scalars['String']['output'];
  modeSource: Scalars['String']['output'];
  persistentConfig: Scalars['Boolean']['output'];
  settings?: Maybe<Scalars['JSON']['output']>;
  setupCompleted: Scalars['Boolean']['output'];
  storageBackend: Scalars['String']['output'];
};

export type AdminSettingsInput = {
  allowUserProviderKeys?: InputMaybe<Scalars['Boolean']['input']>;
  artifactMaxSizeMb?: InputMaybe<Scalars['Int']['input']>;
  auditRetentionDays?: InputMaybe<Scalars['Int']['input']>;
  defaultModel?: InputMaybe<Scalars['String']['input']>;
  defaultProvider?: InputMaybe<Scalars['String']['input']>;
  demoBudgetDailyUsd?: InputMaybe<Scalars['Float']['input']>;
  demoBudgetMonthlyUsd?: InputMaybe<Scalars['Float']['input']>;
  demoEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  demoResetEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  galleryPublic?: InputMaybe<Scalars['Boolean']['input']>;
  guestChatPerHour?: InputMaybe<Scalars['Int']['input']>;
  guestChatPerMinute?: InputMaybe<Scalars['Int']['input']>;
  guestEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  instanceName?: InputMaybe<Scalars['String']['input']>;
  instanceTagline?: InputMaybe<Scalars['String']['input']>;
  maxSessionsPerUser?: InputMaybe<Scalars['Int']['input']>;
  passwordMinLength?: InputMaybe<Scalars['Int']['input']>;
  registrationOpen?: InputMaybe<Scalars['Boolean']['input']>;
  require2fa?: InputMaybe<Scalars['Boolean']['input']>;
  sessionTimeoutHours?: InputMaybe<Scalars['Int']['input']>;
  ssoClientId?: InputMaybe<Scalars['String']['input']>;
  ssoDisplayName?: InputMaybe<Scalars['String']['input']>;
  ssoEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  ssoIssuerUrl?: InputMaybe<Scalars['String']['input']>;
  ssoScopes?: InputMaybe<Scalars['String']['input']>;
  telemetryRetentionDays?: InputMaybe<Scalars['Int']['input']>;
};

export type Agent = {
  config?: Maybe<Scalars['JSON']['output']>;
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  maxTokens: Scalars['Int']['output'];
  modelName: Scalars['String']['output'];
  modelProvider: Scalars['String']['output'];
  name: Scalars['String']['output'];
  promptId?: Maybe<Scalars['String']['output']>;
  promptVersion?: Maybe<Scalars['Int']['output']>;
  published: Scalars['Boolean']['output'];
  publishedAt?: Maybe<Scalars['DateTime']['output']>;
  runs: RunCountedConnection;
  saveOutputAsArtifact: Scalars['Boolean']['output'];
  status: AgentStatus;
  systemPrompt?: Maybe<Scalars['String']['output']>;
  temperature: Scalars['Float']['output'];
  toolIds?: Maybe<Array<Scalars['String']['output']>>;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  version: Scalars['Int']['output'];
  warnings: Array<Scalars['String']['output']>;
  workspaceId: Scalars['ID']['output'];
};


export type AgentRunsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};

export type AgentCostEntry = {
  agentId: Scalars['String']['output'];
  calls: Scalars['Int']['output'];
  costUsd: Scalars['Float']['output'];
  name: Scalars['String']['output'];
  tokens: Scalars['Int']['output'];
};

export type AgentCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<AgentEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type AgentCreateInput = {
  config?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  maxTokens?: InputMaybe<Scalars['Int']['input']>;
  modelName?: InputMaybe<Scalars['String']['input']>;
  modelProvider?: InputMaybe<Scalars['String']['input']>;
  name: Scalars['String']['input'];
  promptId?: InputMaybe<Scalars['String']['input']>;
  promptVersion?: InputMaybe<Scalars['Int']['input']>;
  saveOutputAsArtifact?: InputMaybe<Scalars['Boolean']['input']>;
  systemPrompt?: InputMaybe<Scalars['String']['input']>;
  temperature?: InputMaybe<Scalars['Float']['input']>;
  toolIds?: InputMaybe<Array<Scalars['String']['input']>>;
};

/** An edge in a connection. */
export type AgentEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Agent;
};

export type AgentExecution = {
  agentId: Scalars['ID']['output'];
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  completionTokens?: Maybe<Scalars['Int']['output']>;
  costUsd?: Maybe<Scalars['Float']['output']>;
  createdAt: Scalars['DateTime']['output'];
  durationMs?: Maybe<Scalars['Int']['output']>;
  errorMessage?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  inputData?: Maybe<Scalars['JSON']['output']>;
  outputData?: Maybe<Scalars['JSON']['output']>;
  promptTokens?: Maybe<Scalars['Int']['output']>;
  sessionId?: Maybe<Scalars['String']['output']>;
  startedAt?: Maybe<Scalars['DateTime']['output']>;
  status: ExecutionStatus;
  totalTokens?: Maybe<Scalars['Int']['output']>;
};

export type AgentExecutionCreateInput = {
  inputData?: InputMaybe<Scalars['JSON']['input']>;
  sessionId?: InputMaybe<Scalars['String']['input']>;
};

export type AgentStatus =
  | 'ACTIVE'
  | 'ARCHIVED'
  | 'DRAFT'
  | 'PAUSED';

export type AgentUpdateInput = {
  config?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  maxTokens?: InputMaybe<Scalars['Int']['input']>;
  modelName?: InputMaybe<Scalars['String']['input']>;
  modelProvider?: InputMaybe<Scalars['String']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  promptId?: InputMaybe<Scalars['String']['input']>;
  promptVersion?: InputMaybe<Scalars['Int']['input']>;
  saveOutputAsArtifact?: InputMaybe<Scalars['Boolean']['input']>;
  status?: InputMaybe<AgentStatus>;
  systemPrompt?: InputMaybe<Scalars['String']['input']>;
  temperature?: InputMaybe<Scalars['Float']['input']>;
  toolIds?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type ApiKey = {
  createdAt: Scalars['DateTime']['output'];
  expiresAt?: Maybe<Scalars['DateTime']['output']>;
  id: Scalars['ID']['output'];
  isActive: Scalars['Boolean']['output'];
  keyPrefix: Scalars['String']['output'];
  lastUsedAt?: Maybe<Scalars['DateTime']['output']>;
  name: Scalars['String']['output'];
  scopes: Array<Scalars['String']['output']>;
};

export type ApiKeyCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<ApiKeyEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type ApiKeyCreateInput = {
  expiresAt?: InputMaybe<Scalars['DateTime']['input']>;
  name: Scalars['String']['input'];
  scopes?: InputMaybe<Array<Scalars['String']['input']>>;
};

/** An edge in a connection. */
export type ApiKeyEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: ApiKey;
};

export type Artifact = {
  checksum?: Maybe<Scalars['String']['output']>;
  contentType: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  hasStoredBytes: Scalars['Boolean']['output'];
  id: Scalars['ID']['output'];
  metadata?: Maybe<Scalars['JSON']['output']>;
  name: Scalars['String']['output'];
  runId?: Maybe<Scalars['String']['output']>;
  sizeBytes: Scalars['Int']['output'];
  storageBackend?: Maybe<Scalars['String']['output']>;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  version: Scalars['Int']['output'];
  workspaceId?: Maybe<Scalars['ID']['output']>;
};

export type ArtifactCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<ArtifactEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type ArtifactCreateInput = {
  contentType: Scalars['String']['input'];
  metadata?: InputMaybe<Scalars['JSON']['input']>;
  name: Scalars['String']['input'];
  runId?: InputMaybe<Scalars['String']['input']>;
};

/** An edge in a connection. */
export type ArtifactEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Artifact;
};

export type ArtifactUpdateInput = {
  metadata?: InputMaybe<Scalars['JSON']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
};

export type AuditAction =
  | 'APPROVE'
  | 'CREATE'
  | 'DELETE'
  | 'EXECUTE'
  | 'EXPORT'
  | 'LOGIN'
  | 'LOGOUT'
  | 'READ'
  | 'REJECT'
  | 'ROLE_CHANGE'
  | 'UPDATE';

export type AuditLog = {
  action: AuditAction;
  createdAt: Scalars['DateTime']['output'];
  details?: Maybe<Scalars['JSON']['output']>;
  id: Scalars['ID']['output'];
  ipAddress?: Maybe<Scalars['String']['output']>;
  resourceId?: Maybe<Scalars['String']['output']>;
  resourceType: Scalars['String']['output'];
  userId?: Maybe<Scalars['String']['output']>;
  workspaceId?: Maybe<Scalars['ID']['output']>;
};

export type AuditLogCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<AuditLogEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type AuditLogEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: AuditLog;
};

export type AuthPayload = {
  accessToken?: Maybe<Scalars['String']['output']>;
  challengeToken?: Maybe<Scalars['String']['output']>;
  refreshToken?: Maybe<Scalars['String']['output']>;
  setupRequired: Scalars['Boolean']['output'];
  tokenType: Scalars['String']['output'];
  twoFactorRequired: Scalars['Boolean']['output'];
  user?: Maybe<User>;
};

export type BackupCodesPayload = {
  backupCodes: Array<Scalars['String']['output']>;
};

export type Budget = {
  alerts: Array<BudgetAlert>;
  blocked: Scalars['Boolean']['output'];
  budget: BudgetSettings;
  daily: PeriodCosts;
  monthly: PeriodCosts;
  perAgent: Array<PerAgentLimit>;
  perUser: Array<PerUserLimit>;
};

export type BudgetAlert = {
  agentId?: Maybe<Scalars['String']['output']>;
  current?: Maybe<Scalars['Float']['output']>;
  limit?: Maybe<Scalars['Float']['output']>;
  pct?: Maybe<Scalars['Float']['output']>;
  type: Scalars['String']['output'];
  userId?: Maybe<Scalars['String']['output']>;
};

export type BudgetSettings = {
  alertThresholdPct: Scalars['Int']['output'];
  alertWebhook?: Maybe<Scalars['String']['output']>;
  dailyLimitUsd?: Maybe<Scalars['Float']['output']>;
  hardLimit: Scalars['Boolean']['output'];
  monthlyLimitUsd?: Maybe<Scalars['Float']['output']>;
  perAgentLimits?: Maybe<Scalars['JSON']['output']>;
  perUserLimits?: Maybe<Scalars['JSON']['output']>;
};

export type BudgetUpdateInput = {
  alertThresholdPct?: InputMaybe<Scalars['Int']['input']>;
  alertWebhook?: InputMaybe<Scalars['String']['input']>;
  dailyLimitUsd?: InputMaybe<Scalars['Float']['input']>;
  hardLimit?: InputMaybe<Scalars['Boolean']['input']>;
  monthlyLimitUsd?: InputMaybe<Scalars['Float']['input']>;
  perAgentLimits?: InputMaybe<Scalars['JSON']['input']>;
  perUserLimits?: InputMaybe<Scalars['JSON']['input']>;
};

export type CancelInvitePayload = {
  invite: Invite;
  success: Scalars['Boolean']['output'];
};

export type ClearSessionMemoryPayload = {
  deleted: Scalars['Int']['output'];
  sessionId: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
};

export type CompleteSetupInput = {
  adminEmail: Scalars['String']['input'];
  adminName?: InputMaybe<Scalars['String']['input']>;
  adminPassword?: InputMaybe<Scalars['String']['input']>;
  idToken?: InputMaybe<Scalars['String']['input']>;
  mode?: InputMaybe<Scalars['String']['input']>;
  settings?: InputMaybe<SetupSettingsInput>;
  setupToken?: InputMaybe<Scalars['String']['input']>;
};

export type CompleteSetupPayload = {
  adminEmail: Scalars['String']['output'];
  claimed: Scalars['Boolean']['output'];
  lockedKeysSkipped: Array<Scalars['String']['output']>;
  message: Scalars['String']['output'];
  mode: Scalars['String']['output'];
};

export type ConsolidateMemoryPayload = {
  deleted: Scalars['Int']['output'];
  success: Scalars['Boolean']['output'];
  summarized: Scalars['Int']['output'];
  summaryEntryId?: Maybe<Scalars['String']['output']>;
};

export type ContinueRunInput = {
  decision?: InputMaybe<Scalars['String']['input']>;
  editedArgs?: InputMaybe<Scalars['JSON']['input']>;
  note?: InputMaybe<Scalars['String']['input']>;
};

export type ContinueRunPayload = {
  error?: Maybe<Scalars['String']['output']>;
  model?: Maybe<Scalars['String']['output']>;
  output?: Maybe<Scalars['String']['output']>;
  pendingApproval?: Maybe<Scalars['JSON']['output']>;
  provider?: Maybe<Scalars['String']['output']>;
  runId: Scalars['String']['output'];
  sessionId?: Maybe<Scalars['String']['output']>;
  status: Scalars['String']['output'];
  toolCalls?: Maybe<Scalars['JSON']['output']>;
  usage?: Maybe<Scalars['JSON']['output']>;
};

export type CostBreakdown = {
  byAgent: Array<AgentCostEntry>;
  byUser: Array<UserCostEntry>;
  period: Scalars['String']['output'];
  periodLabel: Scalars['String']['output'];
  startDate: Scalars['String']['output'];
  totalCalls: Scalars['Int']['output'];
  totalCostUsd: Scalars['Float']['output'];
};

export type CreateApiKeyPayload = {
  apiKey: ApiKey;
  fullKey: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
};

export type CreateInvitePayload = {
  invite: Invite;
  inviteToken: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
};

export type CreateWebhookSubscriptionPayload = {
  secret: Scalars['String']['output'];
  subscription: WebhookSubscription;
  success: Scalars['Boolean']['output'];
};

export type CreateWorkflowWebhookTokenPayload = {
  success: Scalars['Boolean']['output'];
  token: Scalars['String']['output'];
  workflowId: Scalars['String']['output'];
};

export type DashboardDemoWorkspace = {
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
};

export type DashboardStats = {
  callCount: Scalars['Int']['output'];
  configuredProviders: Scalars['Int']['output'];
  demoAvailable: Scalars['Boolean']['output'];
  demoWorkspace?: Maybe<DashboardDemoWorkspace>;
  failedCallCount: Scalars['Int']['output'];
  firstWs?: Maybe<Scalars['ID']['output']>;
  isDemo: Scalars['Boolean']['output'];
  isGuest: Scalars['Boolean']['output'];
  keyCount: Scalars['Int']['output'];
  modelCount: Scalars['Int']['output'];
  totalCostUsd: Scalars['Float']['output'];
  totalTokens: Scalars['Int']['output'];
  workspace?: Maybe<WorkspaceDashboardStats>;
  workspaceCount: Scalars['Int']['output'];
  workspaces: Array<DashboardWorkspaceSummary>;
};

export type DashboardWorkspaceSummary = {
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
  role?: Maybe<Scalars['String']['output']>;
};

export type DeleteAgentPayload = {
  affectedWorkflows: Array<Scalars['String']['output']>;
  agent: Agent;
  success: Scalars['Boolean']['output'];
};

export type DeleteApiKeyPayload = {
  apiKey: ApiKey;
  success: Scalars['Boolean']['output'];
};

export type DeleteArtifactPayload = {
  artifact: Artifact;
  success: Scalars['Boolean']['output'];
};

export type DeleteMcpMarketplaceEntryPayload = {
  success: Scalars['Boolean']['output'];
};

export type DeleteMcpServerPayload = {
  mcpServer: McpServer;
  success: Scalars['Boolean']['output'];
};

export type DeleteMemoryEntryPayload = {
  memoryEntry: MemoryEntry;
  success: Scalars['Boolean']['output'];
};

export type DeleteOrchestratorPayload = {
  orchestrator: Orchestrator;
  success: Scalars['Boolean']['output'];
};

export type DeletePromptPayload = {
  prompt: Prompt;
  success: Scalars['Boolean']['output'];
};

export type DeleteProviderConfigPayload = {
  provider: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
};

export type DeleteRunSchedulePayload = {
  schedule: RunSchedule;
  success: Scalars['Boolean']['output'];
};

export type DeleteSecretPayload = {
  secret: Secret;
  success: Scalars['Boolean']['output'];
};

export type DeleteTeamPayload = {
  success: Scalars['Boolean']['output'];
  team: Team;
};

export type DeleteToolPayload = {
  success: Scalars['Boolean']['output'];
  tool: Tool;
};

export type DeleteUserPayload = {
  success: Scalars['Boolean']['output'];
  userId: Scalars['String']['output'];
};

export type DeleteWebhookSubscriptionPayload = {
  subscription: WebhookSubscription;
  success: Scalars['Boolean']['output'];
};

export type DeleteWorkflowPayload = {
  success: Scalars['Boolean']['output'];
  workflow: Workflow;
};

export type DeleteWorkspacePayload = {
  success: Scalars['Boolean']['output'];
  workspace: Workspace;
};

export type DeleteWorkspaceProviderOverridePayload = {
  provider: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
};

export type DemoChatMessageInput = {
  content: Scalars['String']['input'];
  role: Scalars['String']['input'];
};

export type DemoChatPayload = {
  choices: Scalars['JSON']['output'];
  costUsd: Scalars['Float']['output'];
  created: Scalars['DateTime']['output'];
  id: Scalars['String']['output'];
  model: Scalars['String']['output'];
  provider: Scalars['String']['output'];
  remainingHour?: Maybe<Scalars['Int']['output']>;
  remainingMinute?: Maybe<Scalars['Int']['output']>;
  usage: DemoChatUsage;
};

export type DemoChatUsage = {
  completionTokens: Scalars['Int']['output'];
  promptTokens: Scalars['Int']['output'];
  totalTokens: Scalars['Int']['output'];
};

export type DemoPublishedAgent = {
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  modelName?: Maybe<Scalars['String']['output']>;
  modelProvider?: Maybe<Scalars['String']['output']>;
  name?: Maybe<Scalars['String']['output']>;
};

export type DemoSeedPayload = {
  id: Scalars['ID']['output'];
  message: Scalars['String']['output'];
  name?: Maybe<Scalars['String']['output']>;
  slug?: Maybe<Scalars['String']['output']>;
};

export type DemoWorkspace = {
  counts: DemoWorkspaceCounts;
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  isDemo: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  publishedAgents: Array<DemoPublishedAgent>;
  slug: Scalars['String']['output'];
};

export type DemoWorkspaceCounts = {
  agents: Scalars['Int']['output'];
  artifacts: Scalars['Int']['output'];
  memoryEntries: Scalars['Int']['output'];
  prompts: Scalars['Int']['output'];
  tools: Scalars['Int']['output'];
  workflows: Scalars['Int']['output'];
};

export type DetectedProvider = {
  baseUrl?: Maybe<Scalars['String']['output']>;
  defaultModel?: Maybe<Scalars['String']['output']>;
  detected: Scalars['Boolean']['output'];
  label: Scalars['String']['output'];
  provider?: Maybe<Scalars['String']['output']>;
};

export type EvaluationRegression = {
  currentPassRate?: Maybe<Scalars['Float']['output']>;
  message: Scalars['String']['output'];
  previousPassRate?: Maybe<Scalars['Float']['output']>;
  regressionDetected: Scalars['Boolean']['output'];
  threshold?: Maybe<Scalars['Float']['output']>;
};

export type EvaluationResult = {
  actualOutput: Scalars['String']['output'];
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  id: Scalars['ID']['output'];
  input: Scalars['String']['output'];
  judgeReasoning?: Maybe<Scalars['String']['output']>;
  passed: Scalars['Boolean']['output'];
  runId: Scalars['ID']['output'];
  score: Scalars['Float']['output'];
  testCaseId?: Maybe<Scalars['String']['output']>;
};

export type EvaluationResultInput = {
  actualOutput: Scalars['String']['input'];
  input: Scalars['String']['input'];
  judgeReasoning?: InputMaybe<Scalars['String']['input']>;
  passed?: InputMaybe<Scalars['Boolean']['input']>;
  score: Scalars['Float']['input'];
  testCaseId: Scalars['String']['input'];
};

export type EvaluationRun = {
  agentId?: Maybe<Scalars['String']['output']>;
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['ID']['output'];
  modelName?: Maybe<Scalars['String']['output']>;
  results?: Maybe<Scalars['JSON']['output']>;
  status: Scalars['String']['output'];
  suiteId: Scalars['ID']['output'];
  summary?: Maybe<Scalars['JSON']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type EvaluationRunCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<EvaluationRunEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type EvaluationRunCreateInput = {
  agentId?: InputMaybe<Scalars['String']['input']>;
  modelName?: InputMaybe<Scalars['String']['input']>;
  suiteId: Scalars['String']['input'];
};

/** An edge in a connection. */
export type EvaluationRunEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: EvaluationRun;
};

export type EvaluationSuite = {
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
  testCases?: Maybe<Scalars['JSON']['output']>;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type EvaluationSuiteCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<EvaluationSuiteEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type EvaluationSuiteCreateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  name: Scalars['String']['input'];
  testCases?: InputMaybe<Scalars['JSON']['input']>;
};

/** An edge in a connection. */
export type EvaluationSuiteEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: EvaluationSuite;
};

export type EvaluationTestCase = {
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  criteria?: Maybe<Scalars['String']['output']>;
  expectedOutput?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  input: Scalars['String']['output'];
  tags: Array<Scalars['String']['output']>;
};

export type EvaluationTestCaseInput = {
  criteria?: InputMaybe<Scalars['String']['input']>;
  expectedOutput?: InputMaybe<Scalars['String']['input']>;
  input: Scalars['String']['input'];
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type EventSeverity =
  | 'CRITICAL'
  | 'DEBUG'
  | 'ERROR'
  | 'INFO'
  | 'WARNING';

export type ExecutionStatus =
  | 'AWAITING_APPROVAL'
  | 'CANCELLED'
  | 'COMPLETED'
  | 'FAILED'
  | 'PAUSED'
  | 'PENDING'
  | 'RUNNING';

export type ExecutionTrace = {
  execution?: Maybe<Scalars['JSON']['output']>;
  executionId: Scalars['ID']['output'];
  graph?: Maybe<Scalars['JSON']['output']>;
  kind: Scalars['String']['output'];
  llmCalls?: Maybe<Scalars['JSON']['output']>;
  runs: Array<Run>;
  steps: Array<RunStep>;
  telemetryEvents: Array<TelemetryEvent>;
  totals?: Maybe<ExecutionTraceTotals>;
  workspaceId?: Maybe<Scalars['ID']['output']>;
};

export type ExecutionTraceTotals = {
  costUsd: Scalars['Float']['output'];
  graphCostUsd: Scalars['Float']['output'];
  graphTokens: Scalars['Int']['output'];
  ledgerCostUsd: Scalars['Float']['output'];
  ledgerTokens: Scalars['Int']['output'];
  runCostUsd: Scalars['Float']['output'];
  runTokens: Scalars['Int']['output'];
  telemetryEventCostUsd: Scalars['Float']['output'];
  tokens: Scalars['Int']['output'];
  totalsAgree: Scalars['Boolean']['output'];
};

export type FetchModelsInput = {
  apiKey?: InputMaybe<Scalars['String']['input']>;
  baseUrl?: InputMaybe<Scalars['String']['input']>;
};

export type GalleryAgent = {
  authorUsername: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  maxTokens: Scalars['Int']['output'];
  modelName: Scalars['String']['output'];
  modelProvider: Scalars['String']['output'];
  name: Scalars['String']['output'];
  publishedAt?: Maybe<Scalars['DateTime']['output']>;
  status: Scalars['String']['output'];
  systemPrompt?: Maybe<Scalars['String']['output']>;
  temperature: Scalars['Float']['output'];
  toolCount: Scalars['Int']['output'];
  workspaceName: Scalars['String']['output'];
};

export type GalleryAgentCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<GalleryAgentEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type GalleryAgentEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: GalleryAgent;
};

export type Invite = {
  createdAt: Scalars['DateTime']['output'];
  email: Scalars['String']['output'];
  expiresAt?: Maybe<Scalars['DateTime']['output']>;
  id: Scalars['ID']['output'];
  invitedBy?: Maybe<Scalars['String']['output']>;
  invitedByEmail?: Maybe<Scalars['String']['output']>;
  inviterName?: Maybe<Scalars['String']['output']>;
  role: Scalars['String']['output'];
  status: Scalars['String']['output'];
  workspaceId: Scalars['ID']['output'];
  workspaceName?: Maybe<Scalars['String']['output']>;
};

export type InviteCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<InviteEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type InviteCreateInput = {
  email: Scalars['String']['input'];
  role?: InputMaybe<Scalars['String']['input']>;
};

/** An edge in a connection. */
export type InviteEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Invite;
};

export type InvokeMcpToolPayload = {
  data?: Maybe<Scalars['JSON']['output']>;
  error?: Maybe<Scalars['String']['output']>;
  ok: Scalars['Boolean']['output'];
};

export type LogoutPayload = {
  revoked?: Maybe<Scalars['Int']['output']>;
  success: Scalars['Boolean']['output'];
};

export type McpCall = {
  agentId?: Maybe<Scalars['String']['output']>;
  completionTokens: Scalars['Int']['output'];
  costKnown: Scalars['Boolean']['output'];
  costSource: Scalars['String']['output'];
  costUsd: Scalars['Float']['output'];
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  durationMs: Scalars['Int']['output'];
  executionId?: Maybe<Scalars['String']['output']>;
  id: Scalars['String']['output'];
  isError: Scalars['Boolean']['output'];
  modelName: Scalars['String']['output'];
  promptTokens: Scalars['Int']['output'];
  provider: Scalars['String']['output'];
  status: Scalars['String']['output'];
  totalTokens: Scalars['Int']['output'];
};

export type McpCallCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<McpCallEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type McpCallEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: McpCall;
};

export type McpCostByModel = {
  calls: Scalars['Int']['output'];
  costUsd: Scalars['Float']['output'];
  model: Scalars['String']['output'];
  provider: Scalars['String']['output'];
  tokens: Scalars['Int']['output'];
};

export type McpCostByProvider = {
  calls: Scalars['Int']['output'];
  costUsd: Scalars['Float']['output'];
  provider: Scalars['String']['output'];
  tokens: Scalars['Int']['output'];
};

export type McpCostDashboard = {
  byModel: Array<McpCostByModel>;
  byProvider: Array<McpCostByProvider>;
  summary: McpCostSummary;
};

export type McpCostSummary = {
  avgCostPerCall: Scalars['Float']['output'];
  periodDays: Scalars['Int']['output'];
  totalCalls: Scalars['Int']['output'];
  totalCompletionTokens: Scalars['Int']['output'];
  totalCostUsd: Scalars['Float']['output'];
  totalPromptTokens: Scalars['Int']['output'];
  totalTokens: Scalars['Int']['output'];
};

export type McpMarketplaceItem = {
  args: Array<Scalars['String']['output']>;
  authType: Scalars['String']['output'];
  category: Scalars['String']['output'];
  command: Scalars['String']['output'];
  description: Scalars['String']['output'];
  envVars: Array<Scalars['String']['output']>;
  homepage: Scalars['String']['output'];
  id: Scalars['String']['output'];
  name: Scalars['String']['output'];
  tools: Array<Scalars['String']['output']>;
  transport: Scalars['String']['output'];
  url?: Maybe<Scalars['String']['output']>;
};

export type McpMarketplaceItemCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<McpMarketplaceItemEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type McpMarketplaceItemEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: McpMarketplaceItem;
};

export type McpServer = {
  args?: Maybe<Array<Scalars['String']['output']>>;
  authType: Scalars['String']['output'];
  command?: Maybe<Scalars['String']['output']>;
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  enabled: Scalars['Boolean']['output'];
  envNames: Array<Scalars['String']['output']>;
  hasAuthToken: Scalars['Boolean']['output'];
  headerNames: Array<Scalars['String']['output']>;
  id: Scalars['String']['output'];
  lastError?: Maybe<Scalars['String']['output']>;
  lastTestedAt?: Maybe<Scalars['DateTime']['output']>;
  name: Scalars['String']['output'];
  timeoutSeconds: Scalars['Int']['output'];
  toolCount?: Maybe<Scalars['Int']['output']>;
  tools?: Maybe<Scalars['JSON']['output']>;
  transport: Scalars['String']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  url?: Maybe<Scalars['String']['output']>;
  workspaceId?: Maybe<Scalars['String']['output']>;
};

export type McpServerCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<McpServerEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type McpServerCreateInput = {
  args?: InputMaybe<Array<Scalars['String']['input']>>;
  authToken?: InputMaybe<Scalars['String']['input']>;
  authType?: InputMaybe<Scalars['String']['input']>;
  command?: InputMaybe<Scalars['String']['input']>;
  env?: InputMaybe<Scalars['JSON']['input']>;
  headers?: InputMaybe<Scalars['JSON']['input']>;
  name: Scalars['String']['input'];
  timeoutSeconds?: InputMaybe<Scalars['Int']['input']>;
  transport?: InputMaybe<Scalars['String']['input']>;
  url?: InputMaybe<Scalars['String']['input']>;
};

/** An edge in a connection. */
export type McpServerEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: McpServer;
};

export type McpServerRefreshResult = {
  added: Array<Scalars['String']['output']>;
  changed: Array<Scalars['String']['output']>;
  error?: Maybe<Scalars['String']['output']>;
  refreshed: Scalars['Boolean']['output'];
  removed: Array<Scalars['String']['output']>;
  serverId: Scalars['String']['output'];
  tools?: Maybe<Scalars['JSON']['output']>;
};

export type McpServerTestResult = {
  message: Scalars['String']['output'];
  serverId: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
  tools?: Maybe<Scalars['JSON']['output']>;
};

export type McpServerUpdateInput = {
  args?: InputMaybe<Array<Scalars['String']['input']>>;
  authToken?: InputMaybe<Scalars['String']['input']>;
  authType?: InputMaybe<Scalars['String']['input']>;
  command?: InputMaybe<Scalars['String']['input']>;
  enabled?: InputMaybe<Scalars['Boolean']['input']>;
  env?: InputMaybe<Scalars['JSON']['input']>;
  headers?: InputMaybe<Scalars['JSON']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  timeoutSeconds?: InputMaybe<Scalars['Int']['input']>;
  transport?: InputMaybe<Scalars['String']['input']>;
  url?: InputMaybe<Scalars['String']['input']>;
};

export type McpTool = {
  description: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
  schemaDefinition?: Maybe<Scalars['JSON']['output']>;
  serverId: Scalars['String']['output'];
  serverName: Scalars['String']['output'];
  slug: Scalars['String']['output'];
  toolType: Scalars['String']['output'];
};

export type McpToolCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<McpToolEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type McpToolEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: McpTool;
};

export type McpToolInfo = {
  description: Scalars['String']['output'];
  name: Scalars['String']['output'];
};

export type McpToolInfoCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<McpToolInfoEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type McpToolInfoEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: McpToolInfo;
};

export type MemberInput = {
  agentId: Scalars['String']['input'];
  description?: InputMaybe<Scalars['String']['input']>;
  role: Scalars['String']['input'];
};

export type MemberPermissions = {
  createAgents: Scalars['Boolean']['output'];
  deleteAgents: Scalars['Boolean']['output'];
  manageApiKeys: Scalars['Boolean']['output'];
  manageBilling: Scalars['Boolean']['output'];
  manageMembers: Scalars['Boolean']['output'];
  manageProviders: Scalars['Boolean']['output'];
  manageWorkspace: Scalars['Boolean']['output'];
  runWorkflows: Scalars['Boolean']['output'];
  viewTelemetry: Scalars['Boolean']['output'];
};

export type MemberRole = {
  permissions: MemberPermissions;
  role: Scalars['String']['output'];
  userId: Scalars['String']['output'];
};

export type MemoryEntry = {
  agentId?: Maybe<Scalars['ID']['output']>;
  content: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['ID']['output'];
  importanceScore?: Maybe<Scalars['Float']['output']>;
  memoryType: Scalars['String']['output'];
  metadata?: Maybe<Scalars['JSON']['output']>;
  role: Scalars['String']['output'];
  sessionId?: Maybe<Scalars['String']['output']>;
  workspaceId?: Maybe<Scalars['ID']['output']>;
};

export type MemoryEntryCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<MemoryEntryEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type MemoryEntryCreateInput = {
  content: Scalars['String']['input'];
  memoryType?: InputMaybe<Scalars['String']['input']>;
  metadata?: InputMaybe<Scalars['JSON']['input']>;
  role?: InputMaybe<Scalars['String']['input']>;
  sessionId?: InputMaybe<Scalars['String']['input']>;
};

/** An edge in a connection. */
export type MemoryEntryEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: MemoryEntry;
};

export type MemorySession = {
  agentIds: Array<Scalars['String']['output']>;
  entries: MemoryEntryCountedConnection;
  entryCount: Scalars['Int']['output'];
  firstCreatedAt?: Maybe<Scalars['DateTime']['output']>;
  lastCreatedAt?: Maybe<Scalars['DateTime']['output']>;
  preview?: Maybe<Scalars['String']['output']>;
  sessionId: Scalars['String']['output'];
  workspaceId?: Maybe<Scalars['ID']['output']>;
};


export type MemorySessionEntriesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};

export type MemorySessionCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<MemorySessionEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type MemorySessionEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: MemorySession;
};

export type ModelInfo = {
  capabilities: Array<Scalars['String']['output']>;
  contextWindow: Scalars['Int']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['String']['output'];
  inputPricePer1k: Scalars['Float']['output'];
  isActive: Scalars['Boolean']['output'];
  maxOutputTokens: Scalars['Int']['output'];
  modelName: Scalars['String']['output'];
  outputPricePer1k: Scalars['Float']['output'];
  provider: Scalars['String']['output'];
};

export type ModelInfoCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<ModelInfoEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type ModelInfoEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: ModelInfo;
};

export type Mutation = {
  acceptInvite: MemberRole;
  addEvaluationResult: EvaluationResult;
  addEvaluationTestCase: EvaluationTestCase;
  approveWorkflowExecution: WorkflowExecution;
  cancelAgentExecution: AgentExecution;
  cancelInvite: CancelInvitePayload;
  cancelRun: Run;
  cancelWorkflowExecution: WorkflowExecution;
  clearSessionMemory: ClearSessionMemoryPayload;
  cloneGalleryAgent: Agent;
  completeEvaluationRun: EvaluationRun;
  completeSetup: CompleteSetupPayload;
  consolidateMemory: ConsolidateMemoryPayload;
  continueRun: ContinueRunPayload;
  createAbTest: AbTest;
  createAgent: Agent;
  createAgentExecution: AgentExecution;
  createApiKey: CreateApiKeyPayload;
  createArtifact: Artifact;
  createEvaluationRun: EvaluationRun;
  createEvaluationSuite: EvaluationSuite;
  createInvite: CreateInvitePayload;
  createMcpServer: McpServer;
  createOrchestrator: Orchestrator;
  createPrompt: Prompt;
  createPromptVersion: PromptVersion;
  createRunSchedule: RunSchedule;
  createSecret: Secret;
  createTeam: Team;
  createTool: Tool;
  createWebhookSubscription: CreateWebhookSubscriptionPayload;
  createWorkflow: Workflow;
  createWorkflowWebhookToken: CreateWorkflowWebhookTokenPayload;
  createWorkspace: Workspace;
  declineInvite: Invite;
  deleteAgent: DeleteAgentPayload;
  deleteApiKey: DeleteApiKeyPayload;
  deleteArtifact: DeleteArtifactPayload;
  deleteCurrentUser: DeleteUserPayload;
  deleteMcpMarketplaceEntry: DeleteMcpMarketplaceEntryPayload;
  deleteMcpServer: DeleteMcpServerPayload;
  deleteMemoryEntry: DeleteMemoryEntryPayload;
  deleteOrchestrator: DeleteOrchestratorPayload;
  deletePrompt: DeletePromptPayload;
  deleteProviderConfig: DeleteProviderConfigPayload;
  deleteRunSchedule: DeleteRunSchedulePayload;
  deleteSecret: DeleteSecretPayload;
  deleteTeam: DeleteTeamPayload;
  deleteTool: DeleteToolPayload;
  deleteUser: DeleteUserPayload;
  deleteWebhookSubscription: DeleteWebhookSubscriptionPayload;
  deleteWorkflow: DeleteWorkflowPayload;
  deleteWorkspace: DeleteWorkspacePayload;
  deleteWorkspaceProviderOverride: DeleteWorkspaceProviderOverridePayload;
  demoChat: DemoChatPayload;
  disableMcpServer: McpServer;
  enableMcpServer: McpServer;
  executeEvaluationRun: EvaluationRun;
  executeTool: ToolExecuteResult;
  executeWorkflow: WorkflowExecution;
  fetchProviderModels: ProviderModels;
  fetchWorkspaceProviderModels: ProviderModels;
  firebaseSignin: AuthPayload;
  invokeMcpTool: InvokeMcpToolPayload;
  localSignin: AuthPayload;
  localSignup: AuthPayload;
  logout: LogoutPayload;
  logoutAll: LogoutPayload;
  pauseAgentExecution: AgentExecution;
  pauseWorkflowExecution: WorkflowExecution;
  publishAgent: Agent;
  putProviderConfig: ProviderConfig;
  putWorkspaceProviderOverride: WorkspaceProviderOverride;
  recordAbTestResult: AbTestResult;
  recordTelemetryEvent: TelemetryEvent;
  refreshMcpServer: McpServerRefreshResult;
  refreshSession: AuthPayload;
  resetDemo: DemoSeedPayload;
  resetUserTwoFactor: ResetUserTwoFactorPayload;
  resumeAgentExecution: AgentExecution;
  resumeWorkflowExecution: WorkflowExecution;
  retryFailedWebhookDeliveries: Array<WebhookDelivery>;
  retryWebhookDelivery: WebhookDelivery;
  retryWebhookLog: WebhookLog;
  rollbackPromptVersion: PromptVersion;
  rotateWebhookSecret: RotateWebhookSecretPayload;
  runAgent: RunInvocationPayload;
  runOrchestrator: RunInvocationPayload;
  runScheduleNow: RunScheduleNowPayload;
  runSingleNode: WorkflowExecution;
  runTeam: RunInvocationPayload;
  seedDemo: DemoSeedPayload;
  seedMcpModels: SeedMcpModelsPayload;
  startAbTest: AbTest;
  startAgentExecution: AgentExecution;
  startWorkflowExecution: WorkflowExecution;
  stopAbTest: AbTest;
  storeMemory: MemoryEntry;
  testMcpServer: McpServerTestResult;
  testProvider: ProviderTestResult;
  testStorageSettings: StorageTestResult;
  testWebhookDebugger: WebhookLog;
  testWorkspaceProvider: ProviderTestResult;
  twoFactorChallenge: AuthPayload;
  twoFactorDisable: TwoFactorDisablePayload;
  twoFactorRegenerateBackupCodes: BackupCodesPayload;
  twoFactorSetup: TwoFactorSetupPayload;
  twoFactorVerifySetup: TwoFactorVerifySetupPayload;
  unpublishAgent: Agent;
  updateAbTestVariant: AbTestVariant;
  updateAdminSettings: AdminSettings;
  updateAgent: Agent;
  updateArtifact: Artifact;
  updateBudget: Budget;
  updateMcpServer: McpServer;
  updateMemberRole: MemberRole;
  updateOrchestrator: Orchestrator;
  updatePrompt: Prompt;
  updateRunSchedule: RunSchedule;
  updateSecret: Secret;
  updateStorageSettings: StorageSettings;
  updateTeam: Team;
  updateTool: Tool;
  updateUser: User;
  updateWorkflow: Workflow;
  updateWorkspace: Workspace;
  verifyMcpServer: McpServerTestResult;
};


export type MutationAcceptInviteArgs = {
  inviteId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationAddEvaluationResultArgs = {
  input: EvaluationResultInput;
  runId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationAddEvaluationTestCaseArgs = {
  input: EvaluationTestCaseInput;
  suiteId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationApproveWorkflowExecutionArgs = {
  autoRun?: Scalars['Boolean']['input'];
  decision?: InputMaybe<Scalars['String']['input']>;
  id: Scalars['ID']['input'];
  note?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCancelAgentExecutionArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationCancelInviteArgs = {
  inviteId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationCancelRunArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationCancelWorkflowExecutionArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationClearSessionMemoryArgs = {
  sessionId: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationCloneGalleryAgentArgs = {
  id: Scalars['ID']['input'];
  workspaceId?: InputMaybe<Scalars['ID']['input']>;
};


export type MutationCompleteEvaluationRunArgs = {
  runId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationCompleteSetupArgs = {
  input: CompleteSetupInput;
};


export type MutationConsolidateMemoryArgs = {
  agentId?: InputMaybe<Scalars['ID']['input']>;
  maxEntries?: Scalars['Int']['input'];
  sessionId?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type MutationContinueRunArgs = {
  id: Scalars['ID']['input'];
  input: ContinueRunInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateAbTestArgs = {
  input: AbTestCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateAgentArgs = {
  input: AgentCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateAgentExecutionArgs = {
  agentId: Scalars['ID']['input'];
  autoStart?: Scalars['Boolean']['input'];
  input?: InputMaybe<AgentExecutionCreateInput>;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateApiKeyArgs = {
  input: ApiKeyCreateInput;
};


export type MutationCreateArtifactArgs = {
  input: ArtifactCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateEvaluationRunArgs = {
  input: EvaluationRunCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateEvaluationSuiteArgs = {
  input: EvaluationSuiteCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateInviteArgs = {
  input: InviteCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateMcpServerArgs = {
  input: McpServerCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateOrchestratorArgs = {
  input: OrchestratorCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreatePromptArgs = {
  input: PromptCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreatePromptVersionArgs = {
  input: PromptVersionCreateInput;
  promptId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateRunScheduleArgs = {
  input: ScheduleCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateSecretArgs = {
  input: SecretCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateTeamArgs = {
  input: TeamCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateToolArgs = {
  input: ToolCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateWebhookSubscriptionArgs = {
  input: WebhookSubscriptionCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateWorkflowArgs = {
  input: WorkflowCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateWorkflowWebhookTokenArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationCreateWorkspaceArgs = {
  input: WorkspaceCreateInput;
};


export type MutationDeclineInviteArgs = {
  inviteId: Scalars['ID']['input'];
};


export type MutationDeleteAgentArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteApiKeyArgs = {
  id: Scalars['ID']['input'];
};


export type MutationDeleteArtifactArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteMcpMarketplaceEntryArgs = {
  id: Scalars['ID']['input'];
};


export type MutationDeleteMcpServerArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteMemoryEntryArgs = {
  id: Scalars['ID']['input'];
};


export type MutationDeleteOrchestratorArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeletePromptArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteProviderConfigArgs = {
  provider: Scalars['String']['input'];
};


export type MutationDeleteRunScheduleArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteSecretArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteTeamArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteToolArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteUserArgs = {
  id: Scalars['ID']['input'];
};


export type MutationDeleteWebhookSubscriptionArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteWorkflowArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDeleteWorkspaceArgs = {
  id: Scalars['ID']['input'];
};


export type MutationDeleteWorkspaceProviderOverrideArgs = {
  provider: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationDemoChatArgs = {
  agentId: Scalars['ID']['input'];
  messages: Array<DemoChatMessageInput>;
};


export type MutationDisableMcpServerArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationEnableMcpServerArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationExecuteEvaluationRunArgs = {
  runId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationExecuteToolArgs = {
  args?: InputMaybe<Scalars['JSON']['input']>;
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationExecuteWorkflowArgs = {
  deliverEmailTo?: InputMaybe<Scalars['String']['input']>;
  deliverForReal?: Scalars['Boolean']['input'];
  id: Scalars['ID']['input'];
  inputData?: InputMaybe<Scalars['JSON']['input']>;
  isTest?: Scalars['Boolean']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationFetchProviderModelsArgs = {
  input?: InputMaybe<FetchModelsInput>;
  provider: Scalars['String']['input'];
};


export type MutationFetchWorkspaceProviderModelsArgs = {
  input?: InputMaybe<FetchModelsInput>;
  provider: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationFirebaseSigninArgs = {
  idToken: Scalars['String']['input'];
};


export type MutationInvokeMcpToolArgs = {
  args?: InputMaybe<Scalars['JSON']['input']>;
  serverId: Scalars['ID']['input'];
  toolName: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationLocalSigninArgs = {
  email: Scalars['String']['input'];
  password: Scalars['String']['input'];
};


export type MutationLocalSignupArgs = {
  email: Scalars['String']['input'];
  fullName?: InputMaybe<Scalars['String']['input']>;
  password: Scalars['String']['input'];
};


export type MutationPauseAgentExecutionArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationPauseWorkflowExecutionArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationPublishAgentArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationPutProviderConfigArgs = {
  input: ProviderConfigInput;
  provider: Scalars['String']['input'];
};


export type MutationPutWorkspaceProviderOverrideArgs = {
  input: ProviderConfigInput;
  provider: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRecordAbTestResultArgs = {
  input: AbTestResultInput;
  testId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRecordTelemetryEventArgs = {
  executionId?: InputMaybe<Scalars['ID']['input']>;
  input: TelemetryEventCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationRefreshMcpServerArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRefreshSessionArgs = {
  refreshToken: Scalars['String']['input'];
};


export type MutationResetUserTwoFactorArgs = {
  userId: Scalars['ID']['input'];
};


export type MutationResumeAgentExecutionArgs = {
  autoRun?: Scalars['Boolean']['input'];
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationResumeWorkflowExecutionArgs = {
  autoRun?: Scalars['Boolean']['input'];
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRetryFailedWebhookDeliveriesArgs = {
  workspaceId: Scalars['ID']['input'];
};


export type MutationRetryWebhookDeliveryArgs = {
  deliveryId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRetryWebhookLogArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRollbackPromptVersionArgs = {
  promptId: Scalars['ID']['input'];
  version: Scalars['Int']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRotateWebhookSecretArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRunAgentArgs = {
  agentId: Scalars['ID']['input'];
  input: Scalars['String']['input'];
  maxCostUsd?: InputMaybe<Scalars['Float']['input']>;
  maxTokensTotal?: InputMaybe<Scalars['Int']['input']>;
  maxTurns?: InputMaybe<Scalars['Int']['input']>;
  mode?: Scalars['String']['input'];
  sessionId?: InputMaybe<Scalars['String']['input']>;
  triggerSource?: InputMaybe<Scalars['String']['input']>;
  userId?: InputMaybe<Scalars['String']['input']>;
  webhookUrl?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type MutationRunOrchestratorArgs = {
  input: Scalars['String']['input'];
  maxCostUsd?: InputMaybe<Scalars['Float']['input']>;
  maxHandoffs?: InputMaybe<Scalars['Int']['input']>;
  maxTokensTotal?: InputMaybe<Scalars['Int']['input']>;
  maxTurns?: InputMaybe<Scalars['Int']['input']>;
  mode?: Scalars['String']['input'];
  orchestratorId: Scalars['ID']['input'];
  sessionId?: InputMaybe<Scalars['String']['input']>;
  triggerSource?: InputMaybe<Scalars['String']['input']>;
  userId?: InputMaybe<Scalars['String']['input']>;
  webhookUrl?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type MutationRunScheduleNowArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRunSingleNodeArgs = {
  executionId: Scalars['ID']['input'];
  inputOverride?: InputMaybe<Scalars['JSON']['input']>;
  nodeId: Scalars['String']['input'];
  workflowId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationRunTeamArgs = {
  input: Scalars['String']['input'];
  maxCostUsd?: InputMaybe<Scalars['Float']['input']>;
  maxHandoffs?: InputMaybe<Scalars['Int']['input']>;
  maxTokensTotal?: InputMaybe<Scalars['Int']['input']>;
  maxTurns?: InputMaybe<Scalars['Int']['input']>;
  mode?: Scalars['String']['input'];
  sessionId?: InputMaybe<Scalars['String']['input']>;
  teamId: Scalars['ID']['input'];
  triggerSource?: InputMaybe<Scalars['String']['input']>;
  userId?: InputMaybe<Scalars['String']['input']>;
  webhookUrl?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type MutationStartAbTestArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationStartAgentExecutionArgs = {
  autoRun?: Scalars['Boolean']['input'];
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationStartWorkflowExecutionArgs = {
  autoRun?: Scalars['Boolean']['input'];
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationStopAbTestArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationStoreMemoryArgs = {
  agentId?: InputMaybe<Scalars['ID']['input']>;
  input: MemoryEntryCreateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationTestMcpServerArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationTestProviderArgs = {
  provider: Scalars['String']['input'];
};


export type MutationTestWebhookDebuggerArgs = {
  input: WebhookTestInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationTestWorkspaceProviderArgs = {
  provider: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationTwoFactorChallengeArgs = {
  challengeToken: Scalars['String']['input'];
  code: Scalars['String']['input'];
};


export type MutationTwoFactorDisableArgs = {
  code: Scalars['String']['input'];
};


export type MutationTwoFactorSetupArgs = {
  challengeToken?: InputMaybe<Scalars['String']['input']>;
};


export type MutationTwoFactorVerifySetupArgs = {
  challengeToken?: InputMaybe<Scalars['String']['input']>;
  code: Scalars['String']['input'];
};


export type MutationUnpublishAgentArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateAbTestVariantArgs = {
  input: AbTestVariantUpdateInput;
  testId: Scalars['ID']['input'];
  variantId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateAdminSettingsArgs = {
  input: AdminSettingsInput;
};


export type MutationUpdateAgentArgs = {
  id: Scalars['ID']['input'];
  input: AgentUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateArtifactArgs = {
  id: Scalars['ID']['input'];
  input: ArtifactUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateBudgetArgs = {
  input: BudgetUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateMcpServerArgs = {
  id: Scalars['ID']['input'];
  input: McpServerUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateMemberRoleArgs = {
  role: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateOrchestratorArgs = {
  id: Scalars['ID']['input'];
  input: OrchestratorUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdatePromptArgs = {
  id: Scalars['ID']['input'];
  input: PromptUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateRunScheduleArgs = {
  id: Scalars['ID']['input'];
  input: ScheduleUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateSecretArgs = {
  id: Scalars['ID']['input'];
  input: SecretUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateStorageSettingsArgs = {
  input: StorageSettingsInput;
};


export type MutationUpdateTeamArgs = {
  id: Scalars['ID']['input'];
  input: TeamUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateToolArgs = {
  id: Scalars['ID']['input'];
  input: ToolUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateUserArgs = {
  id: Scalars['ID']['input'];
  input: UserUpdateInput;
};


export type MutationUpdateWorkflowArgs = {
  id: Scalars['ID']['input'];
  input: WorkflowUpdateInput;
  workspaceId: Scalars['ID']['input'];
};


export type MutationUpdateWorkspaceArgs = {
  id: Scalars['ID']['input'];
  input: WorkspaceUpdateInput;
};


export type MutationVerifyMcpServerArgs = {
  input: McpServerCreateInput;
  workspaceId: Scalars['ID']['input'];
};

export type Orchestrator = {
  createdAt: Scalars['DateTime']['output'];
  createdBy?: Maybe<Scalars['String']['output']>;
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  maxHandoffs: Scalars['Int']['output'];
  maxRetriesPerMember: Scalars['Int']['output'];
  members: Array<OrchestratorMember>;
  name: Scalars['String']['output'];
  strategy: Scalars['String']['output'];
  supervisorAgentId?: Maybe<Scalars['ID']['output']>;
  supervisorAgentName?: Maybe<Scalars['String']['output']>;
  supervisorDeleted: Scalars['Boolean']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type OrchestratorCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<OrchestratorEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type OrchestratorCreateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  maxHandoffs?: InputMaybe<Scalars['Int']['input']>;
  maxRetriesPerMember?: InputMaybe<Scalars['Int']['input']>;
  members: Array<MemberInput>;
  name: Scalars['String']['input'];
  strategy?: InputMaybe<Scalars['String']['input']>;
  supervisorAgentId?: InputMaybe<Scalars['String']['input']>;
};

/** An edge in a connection. */
export type OrchestratorEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Orchestrator;
};

export type OrchestratorMember = {
  agent?: Maybe<Agent>;
  agentId: Scalars['ID']['output'];
  agentName?: Maybe<Scalars['String']['output']>;
  deleted: Scalars['Boolean']['output'];
  description?: Maybe<Scalars['String']['output']>;
  order: Scalars['Int']['output'];
  role: Scalars['String']['output'];
  toolName?: Maybe<Scalars['String']['output']>;
};

export type OrchestratorUpdateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  maxHandoffs?: InputMaybe<Scalars['Int']['input']>;
  maxRetriesPerMember?: InputMaybe<Scalars['Int']['input']>;
  members?: InputMaybe<Array<MemberInput>>;
  name?: InputMaybe<Scalars['String']['input']>;
  strategy?: InputMaybe<Scalars['String']['input']>;
  supervisorAgentId?: InputMaybe<Scalars['String']['input']>;
};

/** Information to aid in pagination. */
export type PageInfo = {
  /** When paginating forwards, the cursor to continue. */
  endCursor?: Maybe<Scalars['String']['output']>;
  /** When paginating forwards, are there more items? */
  hasNextPage: Scalars['Boolean']['output'];
  /** When paginating backwards, are there more items? */
  hasPreviousPage: Scalars['Boolean']['output'];
  /** When paginating backwards, the cursor to continue. */
  startCursor?: Maybe<Scalars['String']['output']>;
};

export type PerAgentLimit = {
  agentId: Scalars['String']['output'];
  blocked: Scalars['Boolean']['output'];
  limit: Scalars['Float']['output'];
  name: Scalars['String']['output'];
  spent: Scalars['Float']['output'];
};

export type PerUserLimit = {
  blocked: Scalars['Boolean']['output'];
  limit: Scalars['Float']['output'];
  name: Scalars['String']['output'];
  spent: Scalars['Float']['output'];
  userId: Scalars['String']['output'];
};

export type PeriodCosts = {
  byModel?: Maybe<Scalars['JSON']['output']>;
  period: Scalars['String']['output'];
  periodLabel: Scalars['String']['output'];
  startDate: Scalars['String']['output'];
  totalCalls: Scalars['Int']['output'];
  totalCostUsd: Scalars['Float']['output'];
  totalTokens: Scalars['Int']['output'];
};

export type Prompt = {
  createdAt: Scalars['DateTime']['output'];
  currentVersion: Scalars['Int']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  isPublic: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  promptType: Scalars['String']['output'];
  slug?: Maybe<Scalars['String']['output']>;
  tags?: Maybe<Array<Scalars['String']['output']>>;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  versions: PromptVersionCountedConnection;
  workspaceId?: Maybe<Scalars['ID']['output']>;
};


export type PromptVersionsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};

export type PromptCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<PromptEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type PromptCreateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  initialContent?: InputMaybe<Scalars['String']['input']>;
  isPublic?: InputMaybe<Scalars['Boolean']['input']>;
  name: Scalars['String']['input'];
  promptType?: InputMaybe<PromptType>;
  slug?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
};

/** An edge in a connection. */
export type PromptEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Prompt;
};

export type PromptType =
  | 'ASSISTANT'
  | 'SYSTEM'
  | 'TEMPLATE'
  | 'USER';

export type PromptUpdateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  isPublic?: InputMaybe<Scalars['Boolean']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type PromptVersion = {
  charCount?: Maybe<Scalars['Int']['output']>;
  commitMessage?: Maybe<Scalars['String']['output']>;
  content: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['ID']['output'];
  promptId: Scalars['ID']['output'];
  templateVariables?: Maybe<Array<Scalars['String']['output']>>;
  tokenCount?: Maybe<Scalars['Int']['output']>;
  version: Scalars['Int']['output'];
};

export type PromptVersionCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<PromptVersionEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type PromptVersionCreateInput = {
  commitMessage?: InputMaybe<Scalars['String']['input']>;
  content: Scalars['String']['input'];
  templateVariables?: InputMaybe<Array<Scalars['String']['input']>>;
};

/** An edge in a connection. */
export type PromptVersionEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: PromptVersion;
};

export type ProviderConfig = {
  baseUrl?: Maybe<Scalars['String']['output']>;
  createdAt: Scalars['DateTime']['output'];
  defaultModel?: Maybe<Scalars['String']['output']>;
  displayName?: Maybe<Scalars['String']['output']>;
  isConfigured: Scalars['Boolean']['output'];
  keyHint?: Maybe<Scalars['String']['output']>;
  provider: Scalars['String']['output'];
};

export type ProviderConfigCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<ProviderConfigEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type ProviderConfigEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: ProviderConfig;
};

export type ProviderConfigInput = {
  apiKey: Scalars['String']['input'];
  baseUrl?: InputMaybe<Scalars['String']['input']>;
  config?: InputMaybe<Scalars['JSON']['input']>;
  defaultModel?: InputMaybe<Scalars['String']['input']>;
  displayName?: InputMaybe<Scalars['String']['input']>;
};

export type ProviderModels = {
  models: Array<Scalars['String']['output']>;
  provider: Scalars['String']['output'];
};

export type ProviderTestResult = {
  message: Scalars['String']['output'];
  provider: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
};

export type Query = {
  abTest: AbTest;
  abTestResults: AbTestResults;
  abTestVariants: AbTestVariantCountedConnection;
  abTests: AbTestCountedConnection;
  adminSettings: AdminSettings;
  agent: Agent;
  agentRun: Run;
  agentRuns: RunCountedConnection;
  agents: AgentCountedConnection;
  apiKeys: ApiKeyCountedConnection;
  artifact: Artifact;
  artifacts: ArtifactCountedConnection;
  auditLogs: AuditLogCountedConnection;
  budget: Budget;
  costBreakdown: CostBreakdown;
  costSummary: PeriodCosts;
  dashboardStats: DashboardStats;
  demoWorkspace: DemoWorkspace;
  detectProvider: DetectedProvider;
  evaluationRegression: EvaluationRegression;
  evaluationRun: EvaluationRun;
  evaluationRuns: EvaluationRunCountedConnection;
  evaluationSuite: EvaluationSuite;
  evaluationSuites: EvaluationSuiteCountedConnection;
  executionTrace: ExecutionTrace;
  galleryAgent: GalleryAgent;
  galleryAgents: GalleryAgentCountedConnection;
  instanceMcpServers: McpServerCountedConnection;
  invites: InviteCountedConnection;
  mcpCalls: McpCallCountedConnection;
  mcpCosts: McpCostDashboard;
  mcpGatewayTools: McpToolInfoCountedConnection;
  mcpMarketplace: McpMarketplaceItemCountedConnection;
  mcpModels: ModelInfoCountedConnection;
  mcpServer: McpServerCountedConnection;
  mcpServers: McpServerCountedConnection;
  mcpTools: McpToolCountedConnection;
  memberRole: MemberRole;
  memoryEntries: MemoryEntryCountedConnection;
  memoryEntry: MemoryEntry;
  memorySession: MemorySession;
  memorySessions: MemorySessionCountedConnection;
  myInvites: InviteCountedConnection;
  orchestrator: Orchestrator;
  orchestratorRun: Run;
  orchestratorRuns: RunCountedConnection;
  orchestrators: OrchestratorCountedConnection;
  ping: Scalars['String']['output'];
  prompt: Prompt;
  promptVersion: PromptVersion;
  promptVersions: PromptVersionCountedConnection;
  prompts: PromptCountedConnection;
  provider: ProviderConfig;
  providers: ProviderConfigCountedConnection;
  publicPrompts: PromptCountedConnection;
  publicTools: ToolCountedConnection;
  renderPrompt: RenderedPrompt;
  run: Run;
  runSchedule: RunSchedule;
  runSchedules: RunScheduleCountedConnection;
  runs: RunCountedConnection;
  searchMemory: MemoryEntryCountedConnection;
  secret: Secret;
  secrets: SecretCountedConnection;
  setupStatus: SetupStatus;
  ssoConfig: SsoConfig;
  storageSettings: StorageSettings;
  team: Team;
  teamActivity: TeamActivityEntryCountedConnection;
  teamActivityStats: TeamActivityStats;
  teamRun: Run;
  teamRuns: RunCountedConnection;
  teams: TeamCountedConnection;
  telemetryEvents: TelemetryEventCountedConnection;
  telemetryStats: TelemetryStats;
  tool: Tool;
  toolExecutions: ToolExecutionCountedConnection;
  tools: ToolCountedConnection;
  twoFactorStatus: TwoFactorStatus;
  user: User;
  userLookup: User;
  users: UserCountedConnection;
  viewer: User;
  webhookDeliveries: WebhookDeliveryCountedConnection;
  webhookLog: WebhookLog;
  webhookLogs: WebhookLogCountedConnection;
  webhookSubscription: WebhookSubscription;
  webhookSubscriptions: WebhookSubscriptionCountedConnection;
  workflow: Workflow;
  workflowExecution: WorkflowExecution;
  workflowExecutions: WorkflowExecutionCountedConnection;
  workflows: WorkflowCountedConnection;
  workspace: Workspace;
  workspaceProviderOverrides: WorkspaceProviderOverrideCountedConnection;
  workspaceStats: WorkspaceStats;
  workspaces: WorkspaceCountedConnection;
};


export type QueryAbTestArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryAbTestResultsArgs = {
  testId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryAbTestVariantsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  testId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryAbTestsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryAgentArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryAgentRunArgs = {
  agentId: Scalars['ID']['input'];
  runId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryAgentRunsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  agentId: Scalars['ID']['input'];
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryAgentsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryApiKeysArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryArtifactArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryArtifactsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  contentType?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryAuditLogsArgs = {
  action?: InputMaybe<AuditAction>;
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  resourceType?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryBudgetArgs = {
  workspaceId: Scalars['ID']['input'];
};


export type QueryCostBreakdownArgs = {
  period?: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryCostSummaryArgs = {
  period?: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryDashboardStatsArgs = {
  days?: Scalars['Int']['input'];
  workspaceId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryDetectProviderArgs = {
  keyPrefix: Scalars['String']['input'];
};


export type QueryEvaluationRegressionArgs = {
  runId: Scalars['ID']['input'];
  threshold?: Scalars['Float']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryEvaluationRunArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryEvaluationRunsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  suiteId?: InputMaybe<Scalars['ID']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryEvaluationSuiteArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryEvaluationSuitesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryExecutionTraceArgs = {
  executionId: Scalars['ID']['input'];
};


export type QueryGalleryAgentArgs = {
  id: Scalars['ID']['input'];
};


export type QueryGalleryAgentsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryInstanceMcpServersArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryInvitesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryMcpCallsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  executionId?: InputMaybe<Scalars['ID']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  limit?: Scalars['Int']['input'];
  workspaceId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryMcpCostsArgs = {
  days?: Scalars['Int']['input'];
  workspaceId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryMcpGatewayToolsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryMcpMarketplaceArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryMcpModelsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  provider?: InputMaybe<Scalars['String']['input']>;
};


export type QueryMcpServerArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryMcpServersArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryMcpToolsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryMemberRoleArgs = {
  userId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryMemoryEntriesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  agentId?: InputMaybe<Scalars['ID']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  memoryType?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryMemoryEntryArgs = {
  entryId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryMemorySessionArgs = {
  sessionId: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryMemorySessionsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryMyInvitesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryOrchestratorArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryOrchestratorRunArgs = {
  orchestratorId: Scalars['ID']['input'];
  runId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryOrchestratorRunsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  orchestratorId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryOrchestratorsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryPromptArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryPromptVersionArgs = {
  promptId: Scalars['ID']['input'];
  version: Scalars['Int']['input'];
};


export type QueryPromptVersionsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  promptId: Scalars['ID']['input'];
};


export type QueryPromptsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryProviderArgs = {
  name: Scalars['String']['input'];
};


export type QueryProvidersArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryPublicPromptsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryPublicToolsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryRenderPromptArgs = {
  promptId: Scalars['ID']['input'];
  variables?: InputMaybe<Scalars['JSON']['input']>;
  version?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryRunArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryRunScheduleArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryRunSchedulesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  targetId?: InputMaybe<Scalars['ID']['input']>;
  targetType?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryRunsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  parentOnly?: Scalars['Boolean']['input'];
  status?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QuerySearchMemoryArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  agentId?: InputMaybe<Scalars['ID']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  memoryType?: InputMaybe<Scalars['String']['input']>;
  query: Scalars['String']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QuerySecretArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QuerySecretsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryTeamArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryTeamActivityArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryTeamActivityStatsArgs = {
  workspaceId: Scalars['ID']['input'];
};


export type QueryTeamRunArgs = {
  runId: Scalars['ID']['input'];
  teamId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryTeamRunsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  teamId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryTeamsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryTelemetryEventsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  eventType?: InputMaybe<Scalars['String']['input']>;
  executionId?: InputMaybe<Scalars['ID']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  severity?: InputMaybe<EventSeverity>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryTelemetryStatsArgs = {
  days?: Scalars['Int']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryToolArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryToolExecutionsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  toolId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryToolsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  includeInactive?: InputMaybe<Scalars['Boolean']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryUserArgs = {
  id: Scalars['ID']['input'];
};


export type QueryUserLookupArgs = {
  email: Scalars['String']['input'];
};


export type QueryUsersArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type QueryWebhookDeliveriesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  status?: InputMaybe<Scalars['String']['input']>;
  subscriptionId?: InputMaybe<Scalars['ID']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryWebhookLogArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryWebhookLogsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  webhookId?: InputMaybe<Scalars['String']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryWebhookSubscriptionArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryWebhookSubscriptionsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryWorkflowArgs = {
  id: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryWorkflowExecutionArgs = {
  executionId: Scalars['ID']['input'];
  workflowId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryWorkflowExecutionsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  isTest?: InputMaybe<Scalars['Boolean']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workflowId: Scalars['ID']['input'];
  workspaceId: Scalars['ID']['input'];
};


export type QueryWorkflowsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryWorkspaceArgs = {
  id: Scalars['ID']['input'];
};


export type QueryWorkspaceProviderOverridesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
  workspaceId: Scalars['ID']['input'];
};


export type QueryWorkspaceStatsArgs = {
  workspaceId: Scalars['ID']['input'];
};


export type QueryWorkspacesArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};

export type RecentRun = {
  agentId: Scalars['ID']['output'];
  agentName?: Maybe<Scalars['String']['output']>;
  costUsd: Scalars['Float']['output'];
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  failedCalls: Scalars['Int']['output'];
  model: Scalars['String']['output'];
  runId: Scalars['ID']['output'];
  status?: Maybe<Scalars['String']['output']>;
  totalTokens: Scalars['Int']['output'];
};

export type RenderedPrompt = {
  content: Scalars['String']['output'];
  promptId: Scalars['ID']['output'];
  version: Scalars['Int']['output'];
};

export type ResetUserTwoFactorPayload = {
  success: Scalars['Boolean']['output'];
  userId: Scalars['String']['output'];
};

export type RotateWebhookSecretPayload = {
  secret: Scalars['String']['output'];
  subscription: WebhookSubscription;
  success: Scalars['Boolean']['output'];
};

export type Run = {
  agent?: Maybe<Agent>;
  agentId: Scalars['ID']['output'];
  agentName?: Maybe<Scalars['String']['output']>;
  childRunIds: Array<Scalars['ID']['output']>;
  childRuns: RunCountedConnection;
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  completionTokens: Scalars['Int']['output'];
  costUsd: Scalars['Float']['output'];
  durationMs?: Maybe<Scalars['Int']['output']>;
  errorMessage?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  input?: Maybe<Scalars['String']['output']>;
  mode: Scalars['String']['output'];
  output?: Maybe<Scalars['String']['output']>;
  parentRun?: Maybe<Run>;
  parentRunId?: Maybe<Scalars['ID']['output']>;
  promptId?: Maybe<Scalars['String']['output']>;
  promptTokens: Scalars['Int']['output'];
  promptVersion?: Maybe<Scalars['Int']['output']>;
  sessionId?: Maybe<Scalars['String']['output']>;
  startedAt?: Maybe<Scalars['DateTime']['output']>;
  status: WorkflowExecutionStatus;
  stepCount: Scalars['Int']['output'];
  steps: RunStepCountedConnection;
  systemPromptVersion?: Maybe<Scalars['Int']['output']>;
  telemetryEvents: TelemetryEventCountedConnection;
  totalTokens: Scalars['Int']['output'];
  trace?: Maybe<ExecutionTrace>;
  triggerSource: Scalars['String']['output'];
  workspaceId: Scalars['ID']['output'];
};


export type RunChildRunsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type RunStepsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type RunTelemetryEventsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};

export type RunCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<RunEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type RunEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Run;
};

export type RunInvocationPayload = {
  artifactId?: Maybe<Scalars['String']['output']>;
  childRuns?: Maybe<Scalars['JSON']['output']>;
  error?: Maybe<Scalars['String']['output']>;
  handoffs?: Maybe<Scalars['Int']['output']>;
  model?: Maybe<Scalars['String']['output']>;
  output?: Maybe<Scalars['String']['output']>;
  pendingApproval?: Maybe<Scalars['JSON']['output']>;
  provider?: Maybe<Scalars['String']['output']>;
  runId: Scalars['String']['output'];
  sessionId?: Maybe<Scalars['String']['output']>;
  status: Scalars['String']['output'];
  toolCalls?: Maybe<Scalars['JSON']['output']>;
  totalUsage?: Maybe<Scalars['JSON']['output']>;
  usage?: Maybe<Scalars['JSON']['output']>;
};

export type RunSchedule = {
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  createdBy?: Maybe<Scalars['String']['output']>;
  cron?: Maybe<Scalars['String']['output']>;
  enabled: Scalars['Boolean']['output'];
  id: Scalars['ID']['output'];
  input: Scalars['String']['output'];
  lastError?: Maybe<Scalars['String']['output']>;
  lastRunAt?: Maybe<Scalars['String']['output']>;
  lastRunId?: Maybe<Scalars['String']['output']>;
  nextRunAt?: Maybe<Scalars['String']['output']>;
  runAt?: Maybe<Scalars['String']['output']>;
  runCount: Scalars['Int']['output'];
  scheduleType: Scalars['String']['output'];
  targetId: Scalars['String']['output'];
  targetName?: Maybe<Scalars['String']['output']>;
  targetType: Scalars['String']['output'];
  timezone: Scalars['String']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type RunScheduleCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<RunScheduleEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type RunScheduleEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: RunSchedule;
};

export type RunScheduleNowPayload = {
  run: Run;
  status: Scalars['String']['output'];
  success: Scalars['Boolean']['output'];
};

export type RunStep = {
  attempts: Scalars['Int']['output'];
  completionTokens: Scalars['Int']['output'];
  costUsd: Scalars['Float']['output'];
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  durationMs?: Maybe<Scalars['Int']['output']>;
  errorMessage?: Maybe<Scalars['String']['output']>;
  input?: Maybe<Scalars['String']['output']>;
  kind: Scalars['String']['output'];
  model?: Maybe<Scalars['String']['output']>;
  name?: Maybe<Scalars['String']['output']>;
  output?: Maybe<Scalars['String']['output']>;
  promptTokens: Scalars['Int']['output'];
  provider?: Maybe<Scalars['String']['output']>;
  runId?: Maybe<Scalars['ID']['output']>;
  seq: Scalars['Int']['output'];
  status: Scalars['String']['output'];
  toolArgs?: Maybe<Scalars['JSON']['output']>;
  toolName?: Maybe<Scalars['String']['output']>;
  toolVersion?: Maybe<Scalars['String']['output']>;
  userId?: Maybe<Scalars['String']['output']>;
};

export type RunStepCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<RunStepEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type RunStepEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: RunStep;
};

export type ScheduleCreateInput = {
  cron?: InputMaybe<Scalars['String']['input']>;
  input: Scalars['String']['input'];
  runAt?: InputMaybe<Scalars['String']['input']>;
  scheduleType: Scalars['String']['input'];
  targetId: Scalars['String']['input'];
  targetType: Scalars['String']['input'];
  timezone?: InputMaybe<Scalars['String']['input']>;
};

export type ScheduleUpdateInput = {
  cron?: InputMaybe<Scalars['String']['input']>;
  enabled?: InputMaybe<Scalars['Boolean']['input']>;
  input?: InputMaybe<Scalars['String']['input']>;
  runAt?: InputMaybe<Scalars['String']['input']>;
  scheduleType?: InputMaybe<Scalars['String']['input']>;
  timezone?: InputMaybe<Scalars['String']['input']>;
};

export type Secret = {
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  environment?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  isActive: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  provider: Scalars['String']['output'];
  slug: Scalars['String']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type SecretCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<SecretEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type SecretCreateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  environment?: InputMaybe<Scalars['String']['input']>;
  name: Scalars['String']['input'];
  provider?: InputMaybe<SecretProvider>;
  slug?: InputMaybe<Scalars['String']['input']>;
  value: Scalars['String']['input'];
};

/** An edge in a connection. */
export type SecretEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Secret;
};

export type SecretProvider =
  | 'AWS_SECRETS'
  | 'BUILTIN'
  | 'GCP_SECRETS'
  | 'VAULT';

export type SecretUpdateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  isActive?: InputMaybe<Scalars['Boolean']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  value?: InputMaybe<Scalars['String']['input']>;
};

export type SeedMcpModelsPayload = {
  message: Scalars['String']['output'];
  seeded: Scalars['Int']['output'];
};

export type SetupSettingsInput = {
  allowUserProviderKeys?: InputMaybe<Scalars['Boolean']['input']>;
  artifactMaxSizeMb?: InputMaybe<Scalars['Int']['input']>;
  auditRetentionDays?: InputMaybe<Scalars['Int']['input']>;
  defaultModel?: InputMaybe<Scalars['String']['input']>;
  defaultProvider?: InputMaybe<Scalars['String']['input']>;
  demoBudgetDailyUsd?: InputMaybe<Scalars['Float']['input']>;
  demoBudgetMonthlyUsd?: InputMaybe<Scalars['Float']['input']>;
  demoEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  demoResetEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  galleryPublic?: InputMaybe<Scalars['Boolean']['input']>;
  guestChatPerHour?: InputMaybe<Scalars['Int']['input']>;
  guestChatPerMinute?: InputMaybe<Scalars['Int']['input']>;
  guestEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  instanceName?: InputMaybe<Scalars['String']['input']>;
  instanceTagline?: InputMaybe<Scalars['String']['input']>;
  maxSessionsPerUser?: InputMaybe<Scalars['Int']['input']>;
  passwordMinLength?: InputMaybe<Scalars['Int']['input']>;
  registrationOpen?: InputMaybe<Scalars['Boolean']['input']>;
  require2fa?: InputMaybe<Scalars['Boolean']['input']>;
  sessionTimeoutHours?: InputMaybe<Scalars['Int']['input']>;
  ssoClientId?: InputMaybe<Scalars['String']['input']>;
  ssoDisplayName?: InputMaybe<Scalars['String']['input']>;
  ssoEnabled?: InputMaybe<Scalars['Boolean']['input']>;
  ssoIssuerUrl?: InputMaybe<Scalars['String']['input']>;
  ssoScopes?: InputMaybe<Scalars['String']['input']>;
  telemetryRetentionDays?: InputMaybe<Scalars['Int']['input']>;
};

export type SetupStatus = {
  authMode: Scalars['String']['output'];
  defaultModel?: Maybe<Scalars['String']['output']>;
  defaultProvider?: Maybe<Scalars['String']['output']>;
  demoEnabled: Scalars['Boolean']['output'];
  firebaseConfigured: Scalars['Boolean']['output'];
  galleryPublic: Scalars['Boolean']['output'];
  guestEnabled: Scalars['Boolean']['output'];
  instanceName?: Maybe<Scalars['String']['output']>;
  instanceTagline?: Maybe<Scalars['String']['output']>;
  localAuthAvailable: Scalars['Boolean']['output'];
  maxSessionsPerUser: Scalars['Int']['output'];
  mode: Scalars['String']['output'];
  passwordMinLength: Scalars['Int']['output'];
  registrationOpen: Scalars['Boolean']['output'];
  require2fa: Scalars['Boolean']['output'];
  sessionTimeoutHours: Scalars['Int']['output'];
  setupAvailable: Scalars['Boolean']['output'];
  setupCompleted: Scalars['Boolean']['output'];
  setupRequired: Scalars['Boolean']['output'];
  setupTokenRequired: Scalars['Boolean']['output'];
  ssoConfigured: Scalars['Boolean']['output'];
  ssoEnabled: Scalars['Boolean']['output'];
  storageBackend: Scalars['String']['output'];
};

export type SsoConfig = {
  configured: Scalars['Boolean']['output'];
  displayName: Scalars['String']['output'];
  enabled: Scalars['Boolean']['output'];
  issuerUrl: Scalars['String']['output'];
};

export type StorageSettings = {
  accessKeyId?: Maybe<Scalars['String']['output']>;
  addressingStyle?: Maybe<Scalars['String']['output']>;
  bucket?: Maybe<Scalars['String']['output']>;
  endpointUrl?: Maybe<Scalars['String']['output']>;
  keyPrefix?: Maybe<Scalars['String']['output']>;
  locked?: Maybe<Scalars['JSON']['output']>;
  provider: Scalars['String']['output'];
  region?: Maybe<Scalars['String']['output']>;
  secretConfigured: Scalars['Boolean']['output'];
  secretSource: Scalars['String']['output'];
  sources?: Maybe<Scalars['JSON']['output']>;
};

export type StorageSettingsInput = {
  accessKeyId?: InputMaybe<Scalars['String']['input']>;
  addressingStyle?: InputMaybe<Scalars['String']['input']>;
  bucket?: InputMaybe<Scalars['String']['input']>;
  endpointUrl?: InputMaybe<Scalars['String']['input']>;
  keyPrefix?: InputMaybe<Scalars['String']['input']>;
  provider?: InputMaybe<Scalars['String']['input']>;
  region?: InputMaybe<Scalars['String']['input']>;
  secret?: InputMaybe<Scalars['String']['input']>;
};

export type StorageTestResult = {
  backend: Scalars['String']['output'];
  detail?: Maybe<Scalars['String']['output']>;
  ok: Scalars['Boolean']['output'];
};

export type Team = {
  createdAt: Scalars['DateTime']['output'];
  createdBy?: Maybe<Scalars['String']['output']>;
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  maxHandoffs: Scalars['Int']['output'];
  maxRetriesPerMember: Scalars['Int']['output'];
  members: Array<OrchestratorMember>;
  name: Scalars['String']['output'];
  routingMode: Scalars['String']['output'];
  supervisorAgentId: Scalars['ID']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type TeamActivityEntry = {
  action: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  details?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  userId?: Maybe<Scalars['String']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type TeamActivityEntryCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<TeamActivityEntryEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type TeamActivityEntryEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: TeamActivityEntry;
};

export type TeamActivityStats = {
  byAction?: Maybe<Scalars['JSON']['output']>;
  totalEvents: Scalars['Int']['output'];
};

export type TeamCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<TeamEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type TeamCreateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  maxHandoffs?: InputMaybe<Scalars['Int']['input']>;
  maxRetriesPerMember?: InputMaybe<Scalars['Int']['input']>;
  members: Array<MemberInput>;
  name: Scalars['String']['input'];
  routingMode?: InputMaybe<Scalars['String']['input']>;
  supervisorAgentId: Scalars['String']['input'];
};

/** An edge in a connection. */
export type TeamEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Team;
};

export type TeamUpdateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  maxHandoffs?: InputMaybe<Scalars['Int']['input']>;
  maxRetriesPerMember?: InputMaybe<Scalars['Int']['input']>;
  members?: InputMaybe<Array<MemberInput>>;
  name?: InputMaybe<Scalars['String']['input']>;
  routingMode?: InputMaybe<Scalars['String']['input']>;
  supervisorAgentId?: InputMaybe<Scalars['String']['input']>;
};

export type TelemetryEvent = {
  attributes?: Maybe<Scalars['JSON']['output']>;
  costUsd?: Maybe<Scalars['Float']['output']>;
  createdAt: Scalars['DateTime']['output'];
  durationMs?: Maybe<Scalars['Int']['output']>;
  errorMessage?: Maybe<Scalars['String']['output']>;
  eventName: Scalars['String']['output'];
  eventType: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  run?: Maybe<Run>;
  severity: EventSeverity;
  traceId?: Maybe<Scalars['String']['output']>;
};

export type TelemetryEventCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<TelemetryEventEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type TelemetryEventCreateInput = {
  attributes?: InputMaybe<Scalars['JSON']['input']>;
  body?: InputMaybe<Scalars['String']['input']>;
  costUsd?: InputMaybe<Scalars['Float']['input']>;
  durationMs?: InputMaybe<Scalars['Int']['input']>;
  errorMessage?: InputMaybe<Scalars['String']['input']>;
  eventName: Scalars['String']['input'];
  eventType: Scalars['String']['input'];
  severity?: InputMaybe<EventSeverity>;
  spanId?: InputMaybe<Scalars['String']['input']>;
  traceId?: InputMaybe<Scalars['String']['input']>;
};

/** An edge in a connection. */
export type TelemetryEventEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: TelemetryEvent;
};

export type TelemetryStats = {
  agentRuns: Scalars['Int']['output'];
  auditByAction?: Maybe<Scalars['JSON']['output']>;
  avgDurationMs: Scalars['Float']['output'];
  errors: Scalars['Int']['output'];
  eventsByType?: Maybe<Scalars['JSON']['output']>;
  llmCalls: Scalars['Int']['output'];
  llmCostUsd: Scalars['Float']['output'];
  periodDays: Scalars['Int']['output'];
  telemetryEventCostUsd: Scalars['Float']['output'];
  totalCostUsd: Scalars['Float']['output'];
  totalEvents: Scalars['Int']['output'];
  totalTokens: Scalars['Int']['output'];
};

export type Tool = {
  authConfig?: Maybe<Scalars['JSON']['output']>;
  authType: Scalars['String']['output'];
  circuitBreaker?: Maybe<Scalars['JSON']['output']>;
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  isActive: Scalars['Boolean']['output'];
  isPublic: Scalars['Boolean']['output'];
  name: Scalars['String']['output'];
  parameters?: Maybe<Scalars['JSON']['output']>;
  retryConfig?: Maybe<Scalars['JSON']['output']>;
  schemaDefinition?: Maybe<Scalars['JSON']['output']>;
  slug?: Maybe<Scalars['String']['output']>;
  source?: Maybe<Scalars['String']['output']>;
  tags?: Maybe<Array<Scalars['String']['output']>>;
  toolType: Scalars['String']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  version: Scalars['Int']['output'];
  workspaceId?: Maybe<Scalars['ID']['output']>;
};

export type ToolAuthType =
  | 'API_KEY'
  | 'BEARER'
  | 'NONE'
  | 'OAUTH2';

export type ToolCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<ToolEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type ToolCreateInput = {
  authConfig?: InputMaybe<Scalars['JSON']['input']>;
  authType?: InputMaybe<ToolAuthType>;
  description?: InputMaybe<Scalars['String']['input']>;
  isPublic?: InputMaybe<Scalars['Boolean']['input']>;
  name: Scalars['String']['input'];
  parameters?: InputMaybe<Scalars['JSON']['input']>;
  retryConfig?: InputMaybe<Scalars['JSON']['input']>;
  schemaDefinition?: InputMaybe<Scalars['JSON']['input']>;
  slug?: InputMaybe<Scalars['String']['input']>;
  source?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
  toolType?: InputMaybe<ToolType>;
};

/** An edge in a connection. */
export type ToolEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Tool;
};

export type ToolExecuteResult = {
  attempts: Scalars['Int']['output'];
  costUsd: Scalars['Float']['output'];
  durationMs: Scalars['Int']['output'];
  executionId?: Maybe<Scalars['ID']['output']>;
  ok: Scalars['Boolean']['output'];
  result?: Maybe<Scalars['JSON']['output']>;
  toolId: Scalars['ID']['output'];
};

export type ToolExecution = {
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  createdAt: Scalars['DateTime']['output'];
  durationMs?: Maybe<Scalars['Int']['output']>;
  errorMessage?: Maybe<Scalars['String']['output']>;
  executionId?: Maybe<Scalars['ID']['output']>;
  id: Scalars['ID']['output'];
  inputParams?: Maybe<Scalars['JSON']['output']>;
  outputData?: Maybe<Scalars['JSON']['output']>;
  startedAt?: Maybe<Scalars['DateTime']['output']>;
  status: Scalars['String']['output'];
  toolId: Scalars['ID']['output'];
};

export type ToolExecutionCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<ToolExecutionEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type ToolExecutionEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: ToolExecution;
};

export type ToolType =
  | 'BUILTIN'
  | 'CUSTOM'
  | 'HTTP'
  | 'MCP'
  | 'WEBHOOK';

export type ToolUpdateInput = {
  authConfig?: InputMaybe<Scalars['JSON']['input']>;
  authType?: InputMaybe<ToolAuthType>;
  description?: InputMaybe<Scalars['String']['input']>;
  isActive?: InputMaybe<Scalars['Boolean']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  parameters?: InputMaybe<Scalars['JSON']['input']>;
  retryConfig?: InputMaybe<Scalars['JSON']['input']>;
  schemaDefinition?: InputMaybe<Scalars['JSON']['input']>;
  source?: InputMaybe<Scalars['String']['input']>;
  tags?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type TwoFactorDisablePayload = {
  message: Scalars['String']['output'];
};

export type TwoFactorSetupPayload = {
  otpauthUrl: Scalars['String']['output'];
  qrSvgDataUri: Scalars['String']['output'];
  secret: Scalars['String']['output'];
};

export type TwoFactorStatus = {
  backupCodesRemaining: Scalars['Int']['output'];
  enabled: Scalars['Boolean']['output'];
  enrolled: Scalars['Boolean']['output'];
  requiredByPolicy: Scalars['Boolean']['output'];
};

export type TwoFactorVerifySetupPayload = {
  accessToken?: Maybe<Scalars['String']['output']>;
  backupCodes: Array<Scalars['String']['output']>;
  refreshToken?: Maybe<Scalars['String']['output']>;
  user?: Maybe<User>;
};

export type User = {
  avatarUrl?: Maybe<Scalars['String']['output']>;
  createdAt: Scalars['DateTime']['output'];
  email: Scalars['String']['output'];
  fullName?: Maybe<Scalars['String']['output']>;
  id: Scalars['String']['output'];
  isActive: Scalars['Boolean']['output'];
  isSuperuser: Scalars['Boolean']['output'];
  isVerified: Scalars['Boolean']['output'];
  lastLoginAt?: Maybe<Scalars['DateTime']['output']>;
  totpEnabled: Scalars['Boolean']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  username: Scalars['String']['output'];
};

export type UserCostEntry = {
  calls: Scalars['Int']['output'];
  costUsd: Scalars['Float']['output'];
  name: Scalars['String']['output'];
  tokens: Scalars['Int']['output'];
  userId: Scalars['String']['output'];
};

export type UserCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<UserEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type UserEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: User;
};

export type UserUpdateInput = {
  avatarUrl?: InputMaybe<Scalars['String']['input']>;
  email?: InputMaybe<Scalars['String']['input']>;
  fullName?: InputMaybe<Scalars['String']['input']>;
};

export type WebhookDelivery = {
  attempts: Scalars['Int']['output'];
  createdAt: Scalars['DateTime']['output'];
  deliveredAt?: Maybe<Scalars['DateTime']['output']>;
  error?: Maybe<Scalars['String']['output']>;
  event: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  nextRetryAt?: Maybe<Scalars['DateTime']['output']>;
  responseBody?: Maybe<Scalars['String']['output']>;
  status: Scalars['String']['output'];
  statusCode?: Maybe<Scalars['Int']['output']>;
  subscriptionId?: Maybe<Scalars['String']['output']>;
  url: Scalars['String']['output'];
  workspaceId: Scalars['ID']['output'];
};

export type WebhookDeliveryCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<WebhookDeliveryEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type WebhookDeliveryEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: WebhookDelivery;
};

export type WebhookLog = {
  body?: Maybe<Scalars['String']['output']>;
  createdAt: Scalars['DateTime']['output'];
  direction: Scalars['String']['output'];
  durationMs?: Maybe<Scalars['Int']['output']>;
  error?: Maybe<Scalars['String']['output']>;
  headers?: Maybe<Scalars['JSON']['output']>;
  id: Scalars['ID']['output'];
  method: Scalars['String']['output'];
  responseBody?: Maybe<Scalars['String']['output']>;
  statusCode?: Maybe<Scalars['Int']['output']>;
  url: Scalars['String']['output'];
  webhookId: Scalars['String']['output'];
  workspaceId: Scalars['ID']['output'];
};

export type WebhookLogCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<WebhookLogEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type WebhookLogEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: WebhookLog;
};

export type WebhookSubscription = {
  active: Scalars['Boolean']['output'];
  createdAt: Scalars['DateTime']['output'];
  createdBy?: Maybe<Scalars['String']['output']>;
  events: Array<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  secretHint?: Maybe<Scalars['String']['output']>;
  url: Scalars['String']['output'];
  workspaceId: Scalars['ID']['output'];
};

export type WebhookSubscriptionCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<WebhookSubscriptionEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type WebhookSubscriptionCreateInput = {
  events: Array<Scalars['String']['input']>;
  url: Scalars['String']['input'];
};

/** An edge in a connection. */
export type WebhookSubscriptionEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: WebhookSubscription;
};

export type WebhookTestInput = {
  body?: InputMaybe<Scalars['String']['input']>;
  headers?: InputMaybe<Scalars['JSON']['input']>;
  method?: InputMaybe<Scalars['String']['input']>;
  url: Scalars['String']['input'];
};

export type Workflow = {
  createdAt: Scalars['DateTime']['output'];
  dagDefinition?: Maybe<Scalars['JSON']['output']>;
  description?: Maybe<Scalars['String']['output']>;
  executions: WorkflowExecutionCountedConnection;
  id: Scalars['ID']['output'];
  name: Scalars['String']['output'];
  scheduleCron?: Maybe<Scalars['String']['output']>;
  scheduleTimezone?: Maybe<Scalars['String']['output']>;
  status: WorkflowStatus;
  timeoutSeconds?: Maybe<Scalars['Int']['output']>;
  triggerConfig?: Maybe<Scalars['JSON']['output']>;
  triggerType?: Maybe<Scalars['String']['output']>;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  version: Scalars['Int']['output'];
  workspaceId: Scalars['ID']['output'];
};


export type WorkflowExecutionsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};

export type WorkflowCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<WorkflowEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type WorkflowCreateInput = {
  dagDefinition?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  name: Scalars['String']['input'];
  scheduleCron?: InputMaybe<Scalars['String']['input']>;
  scheduleTimezone?: InputMaybe<Scalars['String']['input']>;
  timeoutSeconds?: InputMaybe<Scalars['Int']['input']>;
  triggerConfig?: InputMaybe<Scalars['JSON']['input']>;
  triggerType?: InputMaybe<Scalars['String']['input']>;
};

/** An edge in a connection. */
export type WorkflowEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Workflow;
};

export type WorkflowExecution = {
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  createdAt: Scalars['DateTime']['output'];
  durationMs?: Maybe<Scalars['Int']['output']>;
  errorMessage?: Maybe<Scalars['String']['output']>;
  fromNode?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  inputData?: Maybe<Scalars['JSON']['output']>;
  isTest: Scalars['Boolean']['output'];
  nodes: Array<WorkflowExecutionNode>;
  outputData?: Maybe<Scalars['JSON']['output']>;
  rerunOf?: Maybe<Scalars['ID']['output']>;
  startedAt?: Maybe<Scalars['DateTime']['output']>;
  status: WorkflowExecutionStatus;
  totalCostUsd?: Maybe<Scalars['Float']['output']>;
  totalTokens?: Maybe<Scalars['Int']['output']>;
  triggerEvent?: Maybe<Scalars['JSON']['output']>;
  triggeredBy?: Maybe<Scalars['String']['output']>;
  workflowId: Scalars['ID']['output'];
  workflowVersion?: Maybe<Scalars['Int']['output']>;
};

export type WorkflowExecutionCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<WorkflowExecutionEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type WorkflowExecutionEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: WorkflowExecution;
};

export type WorkflowExecutionNode = {
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  completionTokens?: Maybe<Scalars['Int']['output']>;
  costUsd?: Maybe<Scalars['Float']['output']>;
  durationMs?: Maybe<Scalars['Int']['output']>;
  errorMessage?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  inputData?: Maybe<Scalars['JSON']['output']>;
  modelName?: Maybe<Scalars['String']['output']>;
  modelProvider?: Maybe<Scalars['String']['output']>;
  nodeId: Scalars['String']['output'];
  nodeName?: Maybe<Scalars['String']['output']>;
  nodeType: Scalars['String']['output'];
  outputData?: Maybe<Scalars['JSON']['output']>;
  promptTokens?: Maybe<Scalars['Int']['output']>;
  startedAt?: Maybe<Scalars['DateTime']['output']>;
  status: Scalars['String']['output'];
};

export type WorkflowExecutionStatus =
  | 'AWAITING_APPROVAL'
  | 'CANCELLED'
  | 'COMPLETED'
  | 'FAILED'
  | 'PAUSED'
  | 'PENDING'
  | 'RUNNING';

export type WorkflowStatus =
  | 'ACTIVE'
  | 'ARCHIVED'
  | 'DISABLED'
  | 'DRAFT';

export type WorkflowUpdateInput = {
  dagDefinition?: InputMaybe<Scalars['JSON']['input']>;
  description?: InputMaybe<Scalars['String']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  scheduleCron?: InputMaybe<Scalars['String']['input']>;
  scheduleTimezone?: InputMaybe<Scalars['String']['input']>;
  status?: InputMaybe<WorkflowStatus>;
  timeoutSeconds?: InputMaybe<Scalars['Int']['input']>;
  triggerConfig?: InputMaybe<Scalars['JSON']['input']>;
  triggerType?: InputMaybe<Scalars['String']['input']>;
};

export type Workspace = {
  agents: AgentCountedConnection;
  createdAt: Scalars['DateTime']['output'];
  description?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  isDemo: Scalars['Boolean']['output'];
  memberCount: Scalars['Int']['output'];
  name: Scalars['String']['output'];
  orchestrators: OrchestratorCountedConnection;
  ownerId: Scalars['String']['output'];
  prompts: PromptCountedConnection;
  role?: Maybe<Scalars['String']['output']>;
  slug: Scalars['String']['output'];
  teams: TeamCountedConnection;
  tools: ToolCountedConnection;
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
};


export type WorkspaceAgentsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type WorkspaceOrchestratorsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type WorkspacePromptsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type WorkspaceTeamsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};


export type WorkspaceToolsArgs = {
  after?: InputMaybe<Scalars['String']['input']>;
  before?: InputMaybe<Scalars['String']['input']>;
  first?: InputMaybe<Scalars['Int']['input']>;
  last?: InputMaybe<Scalars['Int']['input']>;
};

export type WorkspaceCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<WorkspaceEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

export type WorkspaceCreateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  name: Scalars['String']['input'];
  slug?: InputMaybe<Scalars['String']['input']>;
};

export type WorkspaceDashboardStats = {
  agentCount: Scalars['Int']['output'];
  artifactCount: Scalars['Int']['output'];
  callCount: Scalars['Int']['output'];
  failedCallCount: Scalars['Int']['output'];
  promptCount: Scalars['Int']['output'];
  recentRuns: Array<RecentRun>;
  runCount: Scalars['Int']['output'];
  secretCount: Scalars['Int']['output'];
  teamCount: Scalars['Int']['output'];
  telemetryErrors: Scalars['Int']['output'];
  telemetryEvents: Scalars['Int']['output'];
  toolCount: Scalars['Int']['output'];
  totalCostUsd: Scalars['Float']['output'];
  totalTokens: Scalars['Int']['output'];
  workflowCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type WorkspaceEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: Workspace;
};

export type WorkspaceProviderOverride = {
  baseUrl?: Maybe<Scalars['String']['output']>;
  createdAt?: Maybe<Scalars['DateTime']['output']>;
  defaultModel?: Maybe<Scalars['String']['output']>;
  displayName?: Maybe<Scalars['String']['output']>;
  isActive: Scalars['Boolean']['output'];
  keyHint?: Maybe<Scalars['String']['output']>;
  lastError?: Maybe<Scalars['String']['output']>;
  lastTestedAt?: Maybe<Scalars['DateTime']['output']>;
  provider: Scalars['String']['output'];
  updatedAt?: Maybe<Scalars['DateTime']['output']>;
  workspaceId: Scalars['ID']['output'];
};

export type WorkspaceProviderOverrideCountedConnection = {
  /** Contains the nodes in this connection */
  edges: Array<WorkspaceProviderOverrideEdge>;
  /** Pagination data for this connection */
  pageInfo: PageInfo;
  totalCount: Scalars['Int']['output'];
};

/** An edge in a connection. */
export type WorkspaceProviderOverrideEdge = {
  /** A cursor for use in pagination */
  cursor: Scalars['String']['output'];
  /** The item at the end of the edge */
  node: WorkspaceProviderOverride;
};

export type WorkspaceStats = {
  agentCount: Scalars['Int']['output'];
  artifactCount: Scalars['Int']['output'];
  memberCount: Scalars['Int']['output'];
  promptCount: Scalars['Int']['output'];
  secretCount: Scalars['Int']['output'];
  toolCount: Scalars['Int']['output'];
  workflowCount: Scalars['Int']['output'];
};

export type WorkspaceUpdateInput = {
  description?: InputMaybe<Scalars['String']['input']>;
  name?: InputMaybe<Scalars['String']['input']>;
  settings?: InputMaybe<Scalars['JSON']['input']>;
};
