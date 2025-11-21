import json 

with open(r"C:\Users\UOS\Desktop\ksce2026src\source\datasets\swebench_lite.json", "r") as file:
    data  = json.load(file)
new_data = []
for instance in data:
    if instance['instance_id']!="astropy__astropy-14182":
        continue
    print(instance['repo'], "="*150)
    print(instance['problem_statement'])
    print(instance['patch'])
    #new_data.append({'repo': instance['repo'], 'problem statement': instance['problem_statement'], 'patch': instance['patch']})
# with open(r"C:\Users\UOS\Desktop\ksce2026src\source\swe\datasets\data.json", "w") as f:
#     json.dump(new_data, f , indent=4)