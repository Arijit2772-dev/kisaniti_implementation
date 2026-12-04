/** Present names from older setup records without rewriting the saved identity. */
export function accountLabel(name: string): string {
  switch (name) {
    case "KisanNiti Demo FPO, Nabha":
      return "KisanNiti FPO, Nabha";
    case "Public demo visitor":
      return "Visitor";
    case "Demo manager":
      return "FPO manager";
    default:
      return name.replace(/\s*\((?:fictional|demo)\)\s*$/i, "").trimEnd() || name;
  }
}
