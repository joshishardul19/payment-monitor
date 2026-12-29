import { USERS_PATH, type UserOut } from "./api";
import LoadError from "./LoadError";
import RecentTransactions from "./RecentTransactions";
import SpendingCard from "./SpendingCard";
import TransactionList from "./TransactionList";
import UserPicker from "./UserPicker";
import { useJson } from "./useJson";
import { setSearchParams, useSearchParams } from "./useSearchParams";

function App() {
  const users = useJson<UserOut[]>(USERS_PATH);
  // The chosen user is in the URL (?user=3), so a refresh or a link keeps it.
  const chosenId = Number(useSearchParams().get("user"));

  const allUsers = users.status === "done" ? users.data : [];
  // No user in the URL, or one that doesn't exist: show the first user.
  const user: UserOut | undefined =
    allUsers.find((u) => u.id === chosenId) ?? allUsers[0];

  return (
    <div className="min-h-svh bg-gray-50 text-gray-600 dark:bg-gray-950 dark:text-gray-400">
      <div className="mx-auto max-w-5xl px-4 pb-12">
        <header className="flex flex-wrap items-center justify-between gap-4 py-6">
          <h1 className="text-2xl font-semibold text-gray-900 dark:text-gray-100">
            Payment Monitor
          </h1>
          {user && (
            <UserPicker
              users={allUsers}
              value={user.id}
              onChange={(id) => setSearchParams({ user: String(id) })}
            />
          )}
        </header>

        <main className="grid gap-6">
          {users.status === "loading" && <p role="status">Loading users…</p>}
          {users.status === "error" && <LoadError state={users} what="users" />}
          {users.status === "done" && !user && (
            <p>
              No users yet. In backend/, run{" "}
              <code>uv run payment-monitor seed --seed 42</code>
            </p>
          )}
          {user && (
            <>
              {/* Side by side on a wide screen, stacked on a narrow one. */}
              <div className="grid items-start gap-6 lg:grid-cols-2">
                <RecentTransactions userId={user.id} />
                <SpendingCard userId={user.id} />
              </div>
              <TransactionList userId={user.id} userName={user.name} />
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
