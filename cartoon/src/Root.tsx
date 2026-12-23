import { Composition } from "remotion";
import { Story, TOTAL } from "./Story";
import { AutoStory, calcAuto, AutoProps } from "./Auto";
import demo from "../public/demo_props.json";
export const RemotionRoot = () => (
  <>
    <Composition id="LunchThief" component={Story} durationInFrames={TOTAL * 30} fps={30} width={1080} height={1920} />
    <Composition id="AutoStory" component={AutoStory} durationInFrames={300} fps={30} width={1080} height={1920}
      defaultProps={demo as unknown as AutoProps} calculateMetadata={calcAuto} />
  </>
);
