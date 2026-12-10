import js from "@eslint/js"
import globals from "globals"
import react from "@eslint-react/eslint-plugin"
import hooks from "eslint-plugin-react-hooks"
import refresh from "eslint-plugin-react-refresh"

const arquivos = ["**/*.{js,jsx}"]

export default [
  {
    ignores: ["dist/**"],
  },
  {
    ...js.configs.recommended,
    files: arquivos,
  },
  {
    ...react.configs.recommended,
    files: arquivos,
  },
  {
    ...hooks.configs.flat.recommended,
    files: arquivos,
  },
  {
    ...react.configs["disable-conflict-eslint-plugin-react-hooks"],
    files: arquivos,
  },
  {
    ...refresh.configs.vite,
    files: arquivos,
    rules: {
      "react-refresh/only-export-components": [
        "warn",
        { allowConstantExport: true },
      ],
    },
  },
  {
    files: arquivos,
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "module",
      globals: globals.browser,
      parserOptions: {
        ecmaFeatures: {
          jsx: true,
        },
      },
    },
  },
]
