import { useState } from "react";
import { USERS_PATH, type UserOut } from "./api";
import TransactionList from "./TransactionList";
import UserPicker from "./UserPicker";
import { useJson } from "./useJson";

function App() {
  return (
    <main>
      <h1>Payment Monitor</h1>
      <Users />
    </main>
  );
}

function Users() {
  const users = useJson<UserOut[]>(USERS_PATH);
  const [chosenId, setChosenId] = useState<number | null>(null);

  if (users.status === "loading") {
    return <p>Loading users…</p>;
  }
  if (users.status === "error") {
    return (
      <p role="alert">
        Could not load users ({users.message}). Is the backend running?
      </p>
    );
  }

  // Until someone picks from the dropdown, show the first user.
  const user: UserOut | undefined =
    users.data.find((u) => u.id === chosenId) ?? users.data[0];
  if (user === undefined) {
    return (
      <p>
        No users yet. In backend/, run{" "}
        <code>uv run payment-monitor seed --seed 42</code>
      </p>
    );
  }

  return (
    <>
      <UserPicker users={users.data} value={user.id} onChange={setChosenId} />
      <TransactionList userId={user.id} userName={user.name} />
    </>
  );
}

export default App;
