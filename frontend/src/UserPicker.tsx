import type { UserOut } from "./api";

interface Props {
  users: UserOut[];
  value: number;
  onChange: (userId: number) => void;
}

function UserPicker({ users, value, onChange }: Props) {
  return (
    <p className="user-picker">
      <label htmlFor="user">User</label>{" "}
      <select
        id="user"
        value={value}
        onChange={(event) => {
          onChange(Number(event.target.value));
        }}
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
