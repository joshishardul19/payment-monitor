import { useState } from "react";
import { USERS_PATH, type UserOut } from "./api";
import LoadMessage from "./LoadMessage";
import RecentTransactions from "./RecentTransactions";
import TransactionList from "./TransactionList";
import UserPicker from "./UserPicker";
import { useJson } from "./useJson";

function App() {
  const users = useJson<UserOut[]>(USERS_PATH);
  const [chosenId, setChosenId] = useState<number | null>(null);

  const allUsers = users.status === "done" ? users.data : [];
  // Until someone picks from the dropdown, show the first user.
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
              onChange={setChosenId}
            />
          )}
        </header>

        <main className="grid gap-6">
          {users.status !== "done" && (
            <LoadMessage state={users} what="users" />
          )}
          {users.status === "done" && !user && (
            <p>
              No users yet. In backend/, run{" "}
              <code>uv run payment-monitor seed --seed 42</code>
            </p>
          )}
          {user && (
            <>
              <RecentTransactions userId={user.id} />
              <TransactionList userId={user.id} userName={user.name} />
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
