# Forms and inputs (Vue)

Vue already has `v-model`, and a rune is a ref or a reactive object that Vue knows. So `v-model` works on a variable declared with `$state` exactly as on a `ref`, with no `.value`:

```vue file=Greeting.vue
<script setup lang="ts">
import { $state } from '@re-runes/vue';

let name = $state('');
</script>

<template>
  <label>Name <input v-model="name" /></label>
  <output>Hello, {{ name || 'stranger' }}</output>
</template>
```

Every sample on this page is run by the test suite.

## A form in one object

Keep the fields of a form in one `$state` object and bind each input to a field. Checks are `$derived` values, so they are always in step with the fields, and the Submit button can follow them:

```vue file=Signup.vue
<script setup lang="ts">
import { $derived, $state } from '@re-runes/vue';

const emit = defineEmits<{ submit: [values: ReturnType<typeof initial>] }>();

const initial = () => ({ name: '', email: '', plan: 'free', seats: 1, agree: false, notes: '', color: 'red' });

let form = $state(initial());
// Which fields were visited: a message is not shown for a field nobody has touched yet.
const touched = $state<Record<string, boolean>>({});

const errors = $derived({
  name: form.name ? '' : 'Name is required',
  email: /^\S+@\S+\.\S+$/.test(form.email) ? '' : 'Enter an email address',
  agree: form.agree ? '' : 'Accept the terms',
});
const valid = $derived(Object.values(errors).every((message) => !message));

function submit() {
  if (!valid) return;
  // A plain copy, to send or to keep.
  emit('submit', $state.snapshot(form));
  form = initial();
  for (const key of Object.keys(touched)) delete touched[key];
}
</script>

<template>
  <form @submit.prevent="submit" @reset.prevent="form = initial()">
    <input aria-label="name" v-model.trim="form.name" @blur="touched.name = true" />
    <p v-if="touched.name && errors.name" role="alert">{{ errors.name }}</p>

    <input aria-label="email" type="email" v-model="form.email" @blur="touched.email = true" />
    <p v-if="touched.email && errors.email" role="alert">{{ errors.email }}</p>

    <select aria-label="plan" v-model="form.plan">
      <option value="free">Free</option>
      <option value="team">Team</option>
    </select>

    <input aria-label="seats" type="number" min="1" v-model.number="form.seats" />

    <textarea aria-label="notes" v-model="form.notes"></textarea>

    <label><input type="radio" value="red" v-model="form.color" /> red</label>
    <label><input type="radio" value="green" v-model="form.color" /> green</label>

    <label><input type="checkbox" v-model="form.agree" /> I agree</label>

    <button type="submit" :disabled="!valid">Sign up</button>
    <button type="reset">Clear</button>
  </form>
</template>
```

What to notice:

- **`v-model` is Vue's.** The modifiers `.trim`, `.number` and `.lazy` work as before, and so do checkboxes (a boolean, or an array of the chosen values), radios and `select`, with `multiple` too.
- **Reset is an assignment.** `form` is a `let`, so `form = initial()` puts the first values back. In `<script setup>` a `let` is a ref, which is what lets the template assign it. A `const` object cannot be assigned: for one, change the fields, or `Object.assign(form, initial())`.
- **`errors` and `valid` are not state.** They are derived, so there is no `watch` to keep them current.
- **`$state.snapshot(form)`** is the plain data to send. Do not send the state object itself.

## A field component

A field component takes `v-model` with `defineModel`. The model is a ref that Vue gives you, so you read it with `.value` (a ref from Vue keeps its `.value`, only your own `$state` loses it):

```vue file=TextField.vue
<script setup lang="ts">
import { $derived } from '@re-runes/vue';

defineProps<{ label: string; error?: string }>();
const model = defineModel<string>({ required: true });
const length = $derived(model.value.length);
</script>

<template>
  <div>
    <label>{{ label }} <input v-model="model" :aria-invalid="Boolean(error)" /></label>
    <small>{{ length }}</small>
    <span v-if="error" role="alert">{{ error }}</span>
  </div>
</template>
```

```vue file=Profile.vue
<script setup lang="ts">
import { $derived, $state } from '@re-runes/vue';
import TextField from './TextField.vue';

const profile = $state({ first: '', last: '' });
const full = $derived(`${profile.first} ${profile.last}`.trim());
</script>

<template>
  <TextField v-model="profile.first" label="First" />
  <TextField v-model="profile.last" label="Last" :error="profile.last ? undefined : 'Required'" />
  <output>{{ full }}</output>
</template>
```

`v-model="profile.first"` binds a field of a rune to the child's model. A `$derived` that reads `model.value` follows it. The same works with the older `modelValue` prop and the `update:modelValue` event.

## A form as a class

When a form has rules, or is shown in several places, make it a class in a `.rune.ts` file. Its fields are runes and its checks are `$derived` fields:

```ts file=login.rune.ts
import { $derived, $state } from '@re-runes/vue';

export class LoginForm {
  email = $state('');
  password = $state('');
  touched = $state(false);

  emailError = $derived(/^\S+@\S+\.\S+$/.test(this.email) ? '' : 'Enter an email address');
  passwordError = $derived(this.password.length >= 8 ? '' : 'At least 8 characters');
  valid = $derived(!this.emailError && !this.passwordError);

  clear() {
    this.email = '';
    this.password = '';
    this.touched = false;
  }
}

// One for the whole app: any component can show or change it.
export const login = new LoginForm();
```

`v-model` binds to a field of an instance, and a component can take the form as a prop:

```vue file=LoginFields.vue
<script setup lang="ts">
import type { LoginForm } from './login.rune';

defineProps<{ form: LoginForm }>();
</script>

<template>
  <input aria-label="email" v-model="form.email" @blur="form.touched = true" />
  <input aria-label="password" type="password" v-model="form.password" @blur="form.touched = true" />
  <p v-if="form.touched && form.emailError" role="alert">{{ form.emailError }}</p>
  <button :disabled="!form.valid">Log in</button>
</template>
```

```vue file=Logins.vue
<script setup lang="ts">
import LoginFields from './LoginFields.vue';
import { LoginForm, login } from './login.rune';

// One for this component only.
const own = new LoginForm();
</script>

<template>
  <section id="shared"><LoginFields :form="login" /><button type="button" @click="login.clear()">Clear</button></section>
  <output>{{ login.valid ? 'ready' : 'incomplete' }}</output>
  <section id="own"><LoginFields :form="own" /></section>
</template>
```

`login` is the same object everywhere, so the `output` follows what is typed in the shared form and ignores the form of the component. A prop is read-only for the component only at its first level: `form.email = …` through the prop is a change of the instance, not of the prop, and Vue allows it.

## Checks that wait: an effect

A check that needs the network does not belong in a `$derived`. Use an `$effect` that waits until typing stops and drops an answer that arrives late. The function it returns runs before the next run, so a new keystroke cancels the old timer:

```vue file=Username.vue
<script setup lang="ts">
import { $effect, $state } from '@re-runes/vue';

const props = defineProps<{ taken: (name: string) => Promise<boolean> }>();

let name = $state('');
let status = $state<'idle' | 'checking' | 'taken' | 'free'>('idle');

$effect(() => {
  const value = name;
  if (!value) {
    status = 'idle';
    return;
  }
  status = 'checking';
  let current = true;
  const timer = setTimeout(async () => {
    const isTaken = await props.taken(value);
    if (current) status = isTaken ? 'taken' : 'free';
  }, 300);
  return () => {
    current = false;
    clearTimeout(timer);
  };
});
</script>

<template>
  <input aria-label="username" v-model="name" />
  <output>{{ status }}</output>
</template>
```

An effect runs in the browser only, so a server render shows `idle`.

## Saving

State written after an `await` is fine:

```vue file=Saving.vue
<script setup lang="ts">
import { $state } from '@re-runes/vue';

const props = defineProps<{ save: (name: string) => Promise<void> }>();

let name = $state('');
let status = $state<'idle' | 'saving' | 'saved' | 'failed'>('idle');

async function submit() {
  status = 'saving';
  try {
    await props.save(name);
    status = 'saved';
  } catch {
    status = 'failed';
  }
}
</script>

<template>
  <form @submit.prevent="submit">
    <input aria-label="name" v-model="name" :disabled="status === 'saving'" />
    <button :disabled="status === 'saving'">{{ status === 'saving' ? 'Saving…' : 'Save' }}</button>
    <output>{{ status }}</output>
  </form>
</template>
```

## Mistakes to avoid

- **Destructuring a form.** `const { name } = $state({ name: '' })` is an error, because `name` would lose its connection. Read `form.name`.
- **Exporting a form variable.** `export let form = $state(…)` that is assigned in its file cannot be exported, because the importer would read a copy. Export a `const` object, a class instance or functions, as `login` is above.
- **Sending the state object.** Use `$state.snapshot(form)`, which is plain data, for `JSON.stringify`, `fetch` and `structuredClone`.
- **Server rendering.** A form in module state is shared by every request. Keep a form that belongs to one user in a component, or see [server rendering](vue-server-rendering.md) for the guard that refuses a write to shared state while a request renders.

## With other form code

- **Form libraries.** VeeValidate, FormKit and the like keep their own state and do not use `$state`. re-runes only changes what it compiles, so they are used as before; this page's samples do not cover them.
- **`vue-tsc` and `true` or `false`.** `let agree = $state(false)` is a `boolean` for `vue-tsc`, so `@click="agree = true"` is not an error. (Before 0.11.4 it was the constant `false`, and the fix was `$state<boolean>(false)`, which still works.) See [Vue limits](vue-limits.md) for a union of literals.

## Next

- [Coming from `ref` and `reactive`](vue-coming-from-ref-reactive.md)
- [`$derived` and `$effect`](vue-derived-and-effect.md)
- [Recipes](vue-recipes.md)
