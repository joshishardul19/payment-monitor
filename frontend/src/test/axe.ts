import axe from "axe-core";

/**
 * Accessibility problems on the page, as readable text. No problems: [].
 *
 * axe finds common mistakes, such as a field without a label. It can't judge
 * everything, so the keyboard and a screen reader still need checking by hand.
 */
export async function findAccessibilityProblems(): Promise<string[]> {
  const { violations } = await axe.run(document.body, {
    // Needs real drawing, and jsdom doesn't draw.
    rules: { "color-contrast": { enabled: false } },
  });
  return violations.map(
    (v) => `${v.id}: ${v.help} (${v.nodes.map((n) => n.html).join(", ")})`,
  );
}
