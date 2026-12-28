import type { UserOut } from "./api";

interface Props {
  users: UserOut[];
  value: number;
  onChange: (userId: number) => void;
}

function UserPicker({ users, value, onChange }: Props) {
  return (
    <p className="flex items-center gap-2">
      <label htmlFor="user">User</label>
      <select
        id="user"
        value={value}
        onChange={(event) => {
          onChange(Number(event.target.value));
        }}
        className="rounded-md border border-gray-400 bg-white px-2 py-1 text-gray-900 dark:border-gray-600 dark:bg-gray-900 dark:text-gray-100"
      >
        {users.map((user) => (
          <option key={user.id} value={user.id}>
            {user.name} ({user.home_country})
          </option>
        ))}
      </select>
    </p>
  );
}

export default UserPicker;
