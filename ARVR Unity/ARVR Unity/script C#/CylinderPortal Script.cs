using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class CylinderPortal : MonoBehaviour
{
    public UIManager uiManager;
    public float gazeTime = 1f;

    private float timer = 0f;
    private bool gazing = false;
    private bool triggered = false;
    private Renderer rend;
  
    private Vector3 startPos;

    void Start()
    {
        startPos = transform.position;
        rend = GetComponent<Renderer>();
        
    }

    void Update()
    {
        if (gazing && !triggered)
        {
            timer += Time.deltaTime;
            if (timer >= gazeTime)
            {
                triggered = true;
                rend.material.color = Color.green;
                
                uiManager.ShowMessage("Startup Transport Energy Cylinder !!!");
            }
        }

        if (triggered)
        {
            transform.position = startPos +
                Vector3.right * Mathf.Sin(Time.time * 3f) * 0.5f;
        }
    }

    public void OnPointerEnter()
    {
        Debug.Log("ENTER CAPSULE");
        gazing = true;
    }

    public void OnPointerExit()
    {
        gazing = false;
        timer = 0f;
    }
}
