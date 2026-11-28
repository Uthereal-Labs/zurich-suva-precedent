// The API shapes that the app uses, named. They come from the generated schema; do not write them by hand.

import type { components } from "./schema";

type Schemas = components["schemas"];

export type Quarter = Schemas["QuarterOutput"];
export type RulingRow = Schemas["RulingRow"];
export type RulingDetail = Schemas["RulingDetail"];
export type Grade = RulingRow["grade"];
export type GradeBasis = RulingRow["basis"];
export type Reason = NonNullable<RulingRow["reason"]>;
export type Novelty = NonNullable<RulingRow["novelty"]>;
export type Outcome = RulingRow["outcome"];
export type Feature = Schemas["Feature"];
export type Claim = Schemas["Claim"];
export type Quote = Schemas["Quote"];
export type Paragraph = Schemas["Paragraph"];
export type TriageCheck = Schemas["TriageOutput"];
export type MovementVerdict = Schemas["HoldingVerdict"];
export type ErrorCode = Schemas["ErrorOutput"]["code"];
export type Decision = Schemas["DecisionOutput"];
export type Annotation = Schemas["AnnotationOutput"];
export type AnnotationInput = Schemas["AnnotationInput"];
export type DecisionEvent = Schemas["EventOutput"];
export type DecisionInput =
  | Schemas["GradeInput"]
  | Schemas["EditInput"]
  | Schemas["ApproveInput"]
  | Schemas["RequestInput"]
  | Schemas["ActionInput"];
export type Action = Schemas["ActionInput"]["action"];
export type ResetResult = Schemas["ResetOutput"];
export type Rules = Schemas["RulesOutput"];
export type RulesInput = Schemas["RulesInput"];
export type Job = Schemas["JobOutput"];
export type Turn = Schemas["TurnOutput"];
export type Step = Schemas["StepOutput"];
export type AnswerCitation = Schemas["CitationOutput"];
export type AnswerLink = Schemas["LinkOutput"];
export type ListFilter = Exclude<AnswerLink["filter"], "">;
export type LegalRule = Schemas["LegalRule"];
export type LawWatch = Schemas["LawWatchOutput"];
export type LawChange = Schemas["LawChange"];
export type UpcomingItem = Schemas["UpcomingItem"];
export type Signal = Schemas["Signal"];
export type SignalKind = Signal["kind"];
export type Topic = RulingRow["topic"];
export type Trends = Schemas["TrendsOutput"];
export type Tally = Pick<Schemas["TopicTally"], "win" | "partial" | "loss">;
export type Gist = Schemas["Gist"];
