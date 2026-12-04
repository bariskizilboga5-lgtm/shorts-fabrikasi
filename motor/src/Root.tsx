import '@fontsource/montserrat/600.css';
import '@fontsource/montserrat/800.css';
import '@fontsource/montserrat/900.css';
import {Composition} from 'remotion';
import {Video} from './Video';
import type {VideoProps} from './tipler';
import ornek from '../ornek-props.json';

export const Root: React.FC = () => (
  <Composition
    id="Video"
    component={Video as unknown as React.FC<Record<string, unknown>>}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={ornek as unknown as Record<string, unknown>}
    calculateMetadata={({props}) => ({durationInFrames: (props as unknown as VideoProps).toplamKare})}
  />
);
