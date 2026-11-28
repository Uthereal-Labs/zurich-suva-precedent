// The two parts of the relevance score that the reading pane shows, and the figures behind the features.

import type { Feature, Rules } from "../api/types";
import { points } from "./data";

/** The features count `cap` points at most; the AI assessment gives the rest of the score. */
export function scoreParts(score: number, features: Feature[], cap: number) {
  const met = features.filter((feature) => feature.met);
  const unmet = features.filter((feature) => !feature.met);
  const featureSum = met.reduce((sum, feature) => sum + points(feature.points), 0);
  const featurePoints = Math.min(featureSum, cap);
  return { met, unmet, featureSum, featurePoints, agentPoints: points(score) - featurePoints };
}

const BRANCH_OF: Partial<Record<Feature["name"], Rules["branches"][number]["branch"]>> = {
  branch_accident: "accident",
  branch_invalidity: "invalidity",
};

/** The figures in the tooltip of a feature: for a branch, the rulings of it that Suva kept in the labelled quarters. */
export function featureFigures(name: Feature["name"], rules: Rules): { k: number; n: number } | undefined {
  const share = rules.branches.find((branch) => branch.branch === BRANCH_OF[name]);
  return share ? { k: share.kept, n: share.rulings } : undefined;
}
