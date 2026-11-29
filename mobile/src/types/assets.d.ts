// Metro image imports (jaise `import logo from "../../assets/icon.png"`) ek asset number dete hain.
declare module "*.png" {
  const value: number;
  export default value;
}
