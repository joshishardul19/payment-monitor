import type { UserOut } from "./api";
import { FIELD_STYLE } from "./styles";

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
        className={FIELD_STYLE}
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
