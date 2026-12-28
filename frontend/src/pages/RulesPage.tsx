import { useAbout } from '../api/queries';
import { SeverityTag } from '../components/Severity';
import { PageHeader, QueryState } from '../components/ui';

export default function RulesPage() {
  return (
    <>
      <PageHeader title="Rules and model" description="What CodeGuard checks, and what it cannot tell you." />
      <QueryState query={useAbout()}>
        {(about) => (
          <div className="space-y-6">
            <section className="panel p-5">
              <h2 className="font-semibold">How the risk score works</h2>
              <div className="mt-2 max-w-prose space-y-3 text-sm">
                <p>
                  The score comes from a logistic regression trained on {about.trainedOnFiles.toLocaleString('en-IN')} Python files
                  from {about.trainedOnProjects} open-source projects, using the bug fixes made in each file during the following year.
                </p>
                <p>
                  <strong>It uses one input: the number of lines of code.</strong> Twelve measurements and a random forest were also tested.
                  On projects the model had never seen, they were no better than size alone.
                </p>
                <p>
                  Given one buggy and one clean file from an unseen project, it ranks the buggy one higher about {Math.round(about.aucOnUnseenProjects * 100)} times
                  in 100. Guessing would give 50. Use it to choose what to read first. It is not the chance that a file has a bug.
                </p>
              </div>
            </section>
            {['Security', 'Bug', 'Maintainability'].map((category) => (
              <section key={category} className="panel">
                <h2 className="border-b border-line px-5 py-3 font-semibold">{category === 'Bug' ? 'Bugs' : category}</h2>
                <ul className="divide-y divide-line">
                  {about.rules.filter((r) => r.category === category).map((r) => (
                    <li key={r.rule} className="grid gap-x-6 gap-y-1 px-5 py-4 text-sm sm:grid-cols-[6rem_15rem_1fr]">
                      <SeverityTag severity={r.severity} />
                      <h3 className="font-semibold">{r.title}</h3>
                      <p className="text-muted">{r.why} {r.fix}</p>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
            <p className="max-w-prose text-sm text-muted">
              The rules read one file at a time. They do not follow data between functions or files, so they can miss problems and can be wrong. Critical and high findings block a review until they are fixed or dismissed.
            </p>
          </div>
        )}
      </QueryState>
    </>
  );
}
